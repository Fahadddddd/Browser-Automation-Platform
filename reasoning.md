# Engineering Reasoning

This document explains the architectural decisions and tradeoffs made while building the browser automation platform.

---

# Goals

The primary goals were:

- build a small but robust system
- maintain clean architecture
- make execution observable
- keep the system explainable
- optimize for developer experience

The project intentionally focuses on clarity and reliability over excessive abstraction.

---

# Why FastAPI

FastAPI was chosen because:

- native async support
- strong websocket support
- excellent developer ergonomics
- clean request validation
- fast iteration speed

Since Playwright automation is asynchronous, FastAPI integrates naturally with the execution model.

---

# Why PostgreSQL

PostgreSQL was selected for:

- reliable persistence
- structured job tracking
- JSON support for event logs
- production-grade stability

The jobs table stores:

- execution state
- extracted results
- screenshots
- logs
- timestamps

This allows deterministic job lifecycle tracking.

---

# Why WebSockets

Polling would have been simpler initially, but websocket streaming provides:

- realtime execution visibility
- better user experience
- observable automation state transitions

Streaming execution events makes the system feel interactive and transparent.

---

# Why Playwright

Playwright was selected because:

- modern browser automation support
- reliable Chromium execution
- async APIs
- screenshot support
- robust navigation handling

It also scales well toward future multi-step automation workflows.

---

# Failure Handling Philosophy

A key design goal was graceful failure handling.

The system normalizes common automation errors into readable UI messages instead of exposing raw stack traces.

Examples:

- invalid domains
- page timeouts
- navigation failures

This improves explainability and user experience.

---

# Why Event Logs Matter

One major problem with automation systems is invisibility.

Without execution logs:
- users do not know what the browser is doing
- debugging becomes difficult
- failures become opaque

Realtime logs significantly improve observability.

---

# Retry Architecture

Instead of mutating failed jobs, retries create entirely new executions.

This keeps job history immutable and easier to reason about.

It also avoids hidden state mutation bugs.

---

# Tradeoffs

Some deliberate tradeoffs were made:

## No Redis Queue

The project currently executes jobs in-process.

For a take-home assignment, this reduces infrastructure complexity while keeping architecture understandable.

In production, Redis + Celery/RQ would be preferable.

---

## Local Screenshot Storage

Screenshots are stored locally for simplicity.

Cloud storage (S3/GCS) would be more scalable in production.

---

## Partial Dockerization

PostgreSQL is containerized, while Playwright execution runs locally.

This avoids heavy browser dependency issues during local Windows development while preserving portability.

---

# Future Scalability

The current structure is intentionally extensible.

Potential next steps:

- distributed queue workers
- browser pools
- authentication
- user accounts
- persistent sessions
- AI-driven automation workflows
- workflow chaining

---

# Final Thoughts

The project prioritizes:

- clean execution flow
- explainable state transitions
- developer clarity
- realtime observability
- robustness under failure

over unnecessary complexity.