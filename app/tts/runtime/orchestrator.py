from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass

from app.core.enums import VoiceProvider
from app.tts.engine import SynthesisRequest, SynthesisResult
from app.tts.registry import EngineRegistry
from app.tts.routing import EngineRoute, EngineRouter, EngineRouteRequest
from app.tts.runtime.cache import CacheStats, SynthesisCache
from app.tts.runtime.circuit_breaker import CircuitBreaker
from app.tts.runtime.metrics import RuntimeMetrics
from app.tts.runtime.types import EngineRuntimeSnapshot, RuntimePolicy


@dataclass(slots=True)
class EngineRuntime:
    policy: RuntimePolicy
    semaphore: asyncio.Semaphore
    circuit: CircuitBreaker
    active_requests: int = 0


class EngineOrchestrator:
    def __init__(
        self,
        *,
        registry: EngineRegistry,
        cache: SynthesisCache,
        policy: RuntimePolicy,
        metrics: RuntimeMetrics | None = None,
        router: EngineRouter | None = None,
    ) -> None:
        self._registry = registry
        self._cache = cache
        self._default_policy = policy
        self._metrics = metrics or RuntimeMetrics()
        self._router = router
        self._runtimes: dict[VoiceProvider, EngineRuntime] = {}
        self._singleflight: dict[str, asyncio.Lock] = {}
        self._singleflight_guard = asyncio.Lock()

    async def route_and_synthesize(
        self,
        route_request: EngineRouteRequest,
        request: SynthesisRequest,
    ) -> tuple[EngineRoute, SynthesisResult]:
        if self._router is None:
            raise RuntimeError("Engine router chưa được cấu hình")
        route = self._router.resolve(route_request)
        voice_id = route.voice.id if route.voice is not None else request.voice_id
        routed_request = SynthesisRequest(
            text=request.text,
            output_path=request.output_path,
            sample_rate=request.sample_rate,
            speed=request.speed,
            volume=request.volume,
            voice_id=voice_id,
            language=request.language,
            output_format=request.output_format,
            pitch=request.pitch,
            stability=request.stability,
            similarity_boost=request.similarity_boost,
            style_intensity=request.style_intensity,
            use_speaker_boost=request.use_speaker_boost,
            speaking_style=request.speaking_style,
            emotion=request.emotion,
        )
        result = await self.synthesize(route.provider, routed_request)
        return route, result

    async def synthesize(
        self,
        provider: VoiceProvider,
        request: SynthesisRequest,
    ) -> SynthesisResult:
        runtime = self._runtime_for(provider)
        cache_key = self._cache.key_for(request, provider=provider.value)
        lock = await self._lock_for(cache_key)
        try:
            async with lock:
                cached = await asyncio.to_thread(
                    self._cache.restore, cache_key, request.output_path
                )
                if cached is not None:
                    self._metrics.record_cache_hit(provider)
                    return cached
                self._metrics.record_cache_miss(provider)
                result = await self._execute(provider, request, runtime)
                await asyncio.to_thread(self._cache.store, cache_key, result)
                return result
        finally:
            await self._release_lock(cache_key, lock)

    async def _execute(
        self,
        provider: VoiceProvider,
        request: SynthesisRequest,
        runtime: EngineRuntime,
    ) -> SynthesisResult:
        engine = self._registry.get(provider)
        runtime.circuit.allow_request()
        last_error: Exception | None = None
        for attempt in range(1, runtime.policy.retry.max_attempts + 1):
            started = time.perf_counter()
            try:
                async with runtime.semaphore:
                    runtime.active_requests += 1
                    try:
                        result = await asyncio.wait_for(
                            engine.synthesize(request),
                            timeout=runtime.policy.timeout_seconds,
                        )
                    finally:
                        runtime.active_requests -= 1
                duration_ms = (time.perf_counter() - started) * 1000.0
                runtime.circuit.record_success()
                self._metrics.record_success(provider, duration_ms)
                return result
            except TimeoutError as exception:
                duration_ms = (time.perf_counter() - started) * 1000.0
                last_error = exception
                self._metrics.record_timeout(provider)
                self._metrics.record_failure(provider, duration_ms, "timeout")
                runtime.circuit.record_failure()
            except Exception as exception:
                duration_ms = (time.perf_counter() - started) * 1000.0
                last_error = exception
                self._metrics.record_failure(provider, duration_ms, str(exception))
                runtime.circuit.record_failure()
            if attempt < runtime.policy.retry.max_attempts:
                await asyncio.sleep(runtime.policy.retry.delay_for_attempt(attempt))
        if last_error is None:
            raise RuntimeError("Synthesis failed without a captured exception")
        raise last_error

    def snapshots(self) -> tuple[EngineRuntimeSnapshot, ...]:
        snapshots: list[EngineRuntimeSnapshot] = []
        for capabilities in self._registry.capabilities():
            provider = capabilities.provider
            runtime = self._runtime_for(provider)
            metrics = self._metrics.for_provider(provider)
            snapshots.append(
                EngineRuntimeSnapshot(
                    provider=provider,
                    circuit_state=runtime.circuit.state,
                    active_requests=runtime.active_requests,
                    max_concurrency=runtime.policy.max_concurrency_per_engine,
                    success_count=metrics.success_count,
                    failure_count=metrics.failure_count,
                    timeout_count=metrics.timeout_count,
                    cache_hit_count=metrics.cache_hit_count,
                    cache_miss_count=metrics.cache_miss_count,
                    average_duration_ms=metrics.average_duration_ms,
                    last_error=metrics.last_error,
                )
            )
        return tuple(snapshots)

    def reset_circuit(self, provider: VoiceProvider) -> None:
        self._runtime_for(provider).circuit.reset()

    def cache_stats(self) -> CacheStats:
        return self._cache.stats()

    def clear_cache(self) -> int:
        return self._cache.clear()

    def prune_cache(self, *, max_age_seconds: float) -> int:
        return self._cache.prune(max_age_seconds=max_age_seconds)

    def _runtime_for(self, provider: VoiceProvider) -> EngineRuntime:
        runtime = self._runtimes.get(provider)
        if runtime is None:
            policy = self._default_policy
            runtime = EngineRuntime(
                policy=policy,
                semaphore=asyncio.Semaphore(policy.max_concurrency_per_engine),
                circuit=CircuitBreaker(
                    failure_threshold=policy.circuit_failure_threshold,
                    recovery_seconds=policy.circuit_recovery_seconds,
                ),
            )
            self._runtimes[provider] = runtime
        return runtime

    async def _lock_for(self, key: str) -> asyncio.Lock:
        async with self._singleflight_guard:
            return self._singleflight.setdefault(key, asyncio.Lock())

    async def _release_lock(self, key: str, lock: asyncio.Lock) -> None:
        async with self._singleflight_guard:
            if not lock.locked() and self._singleflight.get(key) is lock:
                self._singleflight.pop(key, None)
