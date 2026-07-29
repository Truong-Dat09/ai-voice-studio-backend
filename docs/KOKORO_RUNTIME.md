# Kokoro Runtime (Phase 4)

This integration uses the official `hexgrad/kokoro` Python inference package and keeps it optional.
The core backend continues to run when Kokoro and PyTorch are not installed.

## Important language limitation

The official Kokoro runtime does not currently publish Vietnamese (`vi`) as a supported language code.
This release therefore enables Kokoro for English only and intentionally rejects Vietnamese instead of
producing accented or incorrect speech. Vietnamese production voices require a separate Vietnamese-capable
engine or a validated Vietnamese model/voice pack in a later phase.

## Windows installation

1. Run `tools\setup_backend.ps1`.
2. Run `tools\install_kokoro.ps1`.
3. Install the x64 espeak-ng MSI from the official espeak-ng project.
4. Set these values in `.env`:

```env
KOKORO_ENABLED=true
KOKORO_LANG_CODE=a
KOKORO_DEVICE=auto
KOKORO_DEFAULT_VOICE=af_heart
```

5. Run `tools\check_kokoro.ps1`.
6. Start the backend and synthesize English with provider `kokoro`, sample rate `24000`, format `wav`.

## Runtime properties

- Lazy import: heavyweight dependencies load only when enabled.
- Atomic output: audio is written to `.part` and renamed after success.
- PCM WAV: mono, signed 16-bit, 24 kHz.
- CPU fallback: `auto` uses CPU when CUDA is unavailable.
- Lifecycle: model resources initialize and shut down through the Phase 2 plugin manager.
- Validation: empty text, unsupported language/sample rate/format, pitch and invalid speed are rejected.
