# Locked phases

## Phase 1 - Backend Core

Status: LOCKED. Authentication, database, projects, jobs, storage, documents, text processing,
observability and recovery remain compatibility baselines.

## Phase 2 - Engine Framework

Status: LOCKED. Plugin API v1, registry, lifecycle, discovery, runtime policies and engine
administration remain compatibility baselines.

## Phase 3 - Model Manager

Status: LOCKED. Catalog, download, checksum, atomic installation, activation, rollback and
storage accounting remain compatibility baselines.

## Phase 4 - Kokoro Runtime

Status: LOCKED. Kokoro runtime, voice catalog integration and real WAV generation remain
compatibility baselines.

## Phase 5 - Production Multi-Engine Speech Platform

Status: LOCKED. Capability-aware routing, concurrency control, retries, timeouts, circuit
breaking, singleflight synthesis, content-addressed cache, cache integrity validation and
runtime metrics remain compatibility baselines.

## Phase 6 - Durable Job Execution and Scheduling

Status: LOCKED. Priority/FIFO scheduling, delayed delivery, duplicate suppression,
pause/resume, cancellation, reprioritisation, bounded graceful shutdown, startup recovery,
automatic retry with exponential backoff and dead-letter tracking are complete.


Changes to locked phases require migration notes and backward-compatibility tests.

## Phase 7 - Production REST API

Status: LOCKED. Versioned routing, OpenAPI metadata and standardized error envelopes remain compatibility baselines.

## Phase 8 - Authentication, Authorization and Multi-user

Status: LOCKED. JWT access tokens, rotating refresh tokens, API keys, RBAC, login lockout, session inventory, per-session revocation and logout-all remain compatibility baselines.


## Phase 9 - Project Workspace and Storage Management

Status: LOCKED. Project folders, favorites, trash/restore, guarded permanent deletion, duplication, immutable revisions and per-project storage accounting are complete.

## Phase 10 - Production Operations and Deployment

Status: COMPLETE, awaiting Windows and container validation. Production startup validation,
operational metrics, security headers, backup integrity, container packaging, reverse proxy and CI
quality gates are implemented.

## Phase 11 — AI Job Orchestration

Status: **IMPLEMENTATION COMPLETE — AWAITING RELEASE VALIDATION**

Validation required: Ruff, MyPy, full Pytest, and Alembic upgrade.
