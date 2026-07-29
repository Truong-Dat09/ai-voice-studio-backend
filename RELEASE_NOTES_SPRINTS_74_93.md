# Backend 19 — Sprints 74–93

## Sprint 74 — Local Engine Platform
Introduced a dedicated platform layer for free local TTS engines.

## Sprint 75 — Windows Hardware Detection
Detects operating system, CPU threads, physical memory and architecture.

## Sprint 76 — NVIDIA Detection
Uses `nvidia-smi` safely to detect GPU name, CUDA availability and VRAM.

## Sprint 77 — Compute Device Policy
Standardized CPU/CUDA device selection.

## Sprint 78 — Provider Manifests
Added immutable manifests for Kokoro, Chatterbox and Piper.

## Sprint 79 — Commercial Metadata
Provider manifests describe local/free status and Vietnamese support.

## Sprint 80 — Runtime Readiness
Detects installed Python packages and native executables without importing heavy engines.

## Sprint 81 — Compatibility Checks
Rejects engines when CUDA or minimum VRAM requirements are not met.

## Sprint 82 — Balanced Auto Selection
Auto mode prefers Kokoro when it is available.

## Sprint 83 — Quality Auto Selection
Quality mode prefers Chatterbox on a compatible NVIDIA GPU.

## Sprint 84 — CPU Fallback
Piper is selected as the lightweight CPU fallback.

## Sprint 85 — Development Fallback
The deterministic development engine remains available when no real engine is installed.

## Sprint 86 — Professional Tiers
Introduced Standard, Premium and Ultra engine tiers independent from model names.

## Sprint 87 — Fine Speed Controls
Added 0.50x–2.00x speed controls in exact 0.05x steps.

## Sprint 88 — Pitch Controls
Standardized pitch validation from -12 to +12 semitones.

## Sprint 89 — Volume Controls
Standardized volume validation from 50% to 150%.

## Sprint 90 — Long-form Policy
Default job capacity is 50,000 characters.

## Sprint 91 — Hard Capacity
Commercial hard limit is 500,000 characters per job.

## Sprint 92 — Capacity Estimation API
Added chunk estimation for long-form documents.

## Sprint 93 — Engine Platform API
Added authenticated endpoints for overview, readiness, recommendation, tuning constraints and capacity.

## New endpoints

- `GET /api/v1/engine-platform/overview`
- `GET /api/v1/engine-platform/tuning-constraints`
- `POST /api/v1/engine-platform/capacity`

This release prepares real model installation while keeping heavy ML dependencies optional and isolated.
