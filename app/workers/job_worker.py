from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.enums import ErrorCategory, JobStatus, TTSStage
from app.core.timezone import utc_now
from app.models.job import Job
from app.queue.job_queue import JobQueue
from app.queue.types import QueuePriority, RetryRequest
from app.realtime.job_events import JobEventHub
from app.repositories.job_repository import JobRepository
from app.repositories.voice_studio_repository import VoiceStudioRepository
from app.schemas.job_event import JobEvent
from app.services.commercial_service import CommercialService
from app.services.reliability_service import ReliabilityService
from app.workers.job_processor import JobCancelledError, JobProcessor
from app.workers.worker_registry import WorkerRegistry

logger = logging.getLogger("app.worker")


class JobWorker:
    def __init__(
        self,
        *,
        name: str,
        queue: JobQueue,
        session_factory: async_sessionmaker[AsyncSession],
        processor: JobProcessor,
        event_hub: JobEventHub,
        registry: WorkerRegistry,
    ) -> None:
        self._name = name
        self._queue = queue
        self._session_factory = session_factory
        self._processor = processor
        self._event_hub = event_hub
        self._repository = JobRepository()
        self._voice_studio_repository = VoiceStudioRepository()
        self._commercial_service = CommercialService()
        self._reliability_service = ReliabilityService()
        self._registry = registry

    async def run(self) -> None:
        await self._registry.register(self._name)
        await self._registry.mark_idle(self._name)
        logger.info("Worker %s started", self._name)

        try:
            while True:
                await self._registry.heartbeat(self._name)
                job_id = await self._queue.dequeue()
                retry_request: RetryRequest | None = None
                try:
                    if job_id is None:
                        await self._registry.mark_stopping(self._name)
                        return
                    await self._registry.mark_busy(self._name, job_id)
                    retry_request = await self._process_job(job_id)
                    await self._registry.record_success(self._name)
                except asyncio.CancelledError:
                    raise
                except Exception:
                    await self._registry.record_failure(self._name)
                    logger.exception("Worker %s failed to process job %s", self._name, job_id)
                finally:
                    await self._queue.mark_done(job_id)
                    if job_id is not None:
                        await self._registry.mark_idle(self._name)

                if retry_request is not None:
                    queued = await self._queue.enqueue(
                        retry_request.job_id,
                        priority=retry_request.priority,
                        delay_seconds=retry_request.delay_seconds,
                    )
                    if queued:
                        logger.warning(
                            "Worker %s scheduled retry for job %s in %.2f seconds",
                            self._name,
                            retry_request.job_id,
                            retry_request.delay_seconds,
                        )
        finally:
            await self._registry.mark_stopped(self._name)

    async def _publish(self, job: Job) -> None:
        await self._event_hub.publish(
            JobEvent(
                job_id=job.id,
                status=job.status,
                stage=job.current_stage,
                progress=job.progress,
                cancel_requested=job.cancel_requested,
                output_file_path=job.output_file_path,
                error_message=job.error_message,
                estimated_duration_seconds=job.estimated_duration_seconds,
            )
        )

    async def _process_job(self, job_id: UUID) -> RetryRequest | None:
        async with self._session_factory() as session:
            job = await self._repository.get_by_id(session, job_id)
            if job is None or job.status != JobStatus.QUEUED:
                return None

            if job.cancel_requested:
                await self._repository.mark_cancelled(session, job, utc_now())
                await session.commit()
                await self._publish(job)
                return None

            await self._repository.mark_processing(session, job, utc_now())
            await session.commit()
            await self._publish(job)

            async def update_progress(stage: TTSStage, progress: int) -> None:
                await self._repository.update_progress(session, job, stage=stage, progress=progress)
                await session.commit()
                await self._publish(job)

            async def is_cancelled() -> bool:
                await session.refresh(job, attribute_names=["cancel_requested"])
                return bool(job.cancel_requested)

            attempt = await self._reliability_service.start_attempt(
                session,
                job=job,
                timeout_seconds=settings.default_job_timeout_seconds,
                started_at=utc_now(),
            )
            await session.commit()
            voice_configuration = await self._voice_studio_repository.get_job_configuration(
                session, job_id=job.id
            )
            retry_request: RetryRequest | None = None
            try:
                output_path, duration_seconds = await asyncio.wait_for(
                    self._processor.process(
                        job=job,
                        update_progress=update_progress,
                        is_cancelled=is_cancelled,
                        voice_configuration=voice_configuration,
                    ),
                    timeout=settings.default_job_timeout_seconds,
                )
            except JobCancelledError:
                completed_at = utc_now()
                await self._repository.mark_cancelled(session, job, completed_at)
                await self._reliability_service.finish_failure(
                    session,
                    attempt=attempt,
                    completed_at=completed_at,
                    category=ErrorCategory.CANCELLED,
                    message="Job cancelled",
                    retryable=False,
                    dead_lettered=False,
                )
            except Exception as exception:
                completed_at = utc_now()
                category, retryable = self._reliability_service.classify(exception)
                retry_allowed = (
                    retryable
                    and attempt.attempt_number < job.max_attempts
                )
                await self._reliability_service.finish_failure(
                    session,
                    attempt=attempt,
                    completed_at=completed_at,
                    category=category,
                    message=str(exception),
                    retryable=retryable,
                    dead_lettered=not retry_allowed,
                )
                if retry_allowed:
                    await self._repository.reset_for_retry(session, job)
                    retry_request = RetryRequest(
                        job_id=job.id,
                        delay_seconds=self._retry_delay(attempt.attempt_number),
                        priority=QueuePriority.HIGH,
                    )
                else:
                    await self._repository.mark_failed(
                        session,
                        job,
                        error_message=str(exception),
                        completed_at=completed_at,
                    )
            else:
                completed_at = utc_now()
                await self._repository.mark_completed(
                    session,
                    job,
                    output_file_path=output_path,
                    estimated_duration_seconds=duration_seconds,
                    completed_at=completed_at,
                )
                await self._reliability_service.finish_success(
                    session, attempt=attempt, completed_at=completed_at
                )
                output_size = Path(output_path).stat().st_size
                await self._commercial_service.record_audio_generated(
                    session,
                    user_id=job.user_id,
                    job_id=job.id,
                    storage_bytes=output_size,
                )

            await session.commit()
            await self._publish(job)
            return retry_request

    @staticmethod
    def _retry_delay(attempt_number: int) -> float:
        """Capped exponential backoff: 1, 2, 4, ... up to 60 seconds."""
        return float(min(60, 2 ** max(0, attempt_number - 1)))
