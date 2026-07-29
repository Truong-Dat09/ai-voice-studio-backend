# Locked phases

## Phase 1 - Backend Core

Status: LOCKED. Authentication, database, projects, jobs, queue, workers, storage,
documents, text processing, observability and recovery remain compatibility baselines.

## Phase 2 - Engine Framework

Status: LOCKED. Plugin API v1, registry, lifecycle, discovery, runtime policies and
engine administration remain compatibility baselines.

Changes to locked phases require migration notes and backward-compatibility tests.

## Phase 3 - Model Manager

Status: LOCKED. Catalog, download, checksum, atomic installation, activation, rollback and
storage accounting remain compatibility baselines.

## Phase 4 - Kokoro Runtime

Status: LOCKED. Ruff, MyPy, the full Pytest suite and the real Kokoro WAV smoke test were verified on Windows.


## Phase 5 - Production Multi-Engine Speech Platform

Status: LOCKED. Capability-aware routing, concurrency control, retries, timeouts,
circuit breaking, singleflight synthesis, content-addressed cache, atomic restore,
cache integrity validation, runtime metrics and maintenance APIs remain compatibility baselines.

## Active development

- Phase 6 — Durable Job Execution and Scheduling: IN PROGRESS
  - Sprint 6.1 — Priority Queue and Delayed Delivery: COMPLETE
