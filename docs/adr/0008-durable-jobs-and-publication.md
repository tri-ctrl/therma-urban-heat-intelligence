# ADR 0008 — Durable leases and verified provenance publication

Status: accepted for local orchestration. Scientific algorithms remain disabled.

Java owns the control schema, including immutable run input snapshots, durable
jobs, progress events (the transactionally written outbox) and artifact references.
Python never mutates control tables. PostgreSQL is the queue authority; Redis
availability does not determine job durability. Competing consumers claim rows
with `FOR UPDATE SKIP LOCKED`, following the queue use described in the
[PostgreSQL 16 SELECT documentation](https://www.postgresql.org/docs/16/sql-select.html).

Each claim increments an attempt and receives an unpredictable UUID fencing token
and a 120 second lease. Heartbeats renew every 30 seconds, with monotonic progress
within an attempt. Lease acquisition reaps at most 50 expired jobs per transaction.
Transient failures and expirations retry at most three attempts, with 5/10/20 second
exponential delay plus 0–2 seconds jitter; invalid input is terminal. A terminal
failure does not retry. Cancellation immediately revokes publication authority and
the consumer stops at a bounded read window/heartbeat. Retry resets progress, and
retains failure history in events. Service identity is checked before transactions
and again at each internal controller entry. Development tokens remain local fixtures.

Manifest bytes stage at a project/run/attempt-token prefix. The API constructs the
expected manifest from the immutable snapshot, not worker-supplied paths or JSON.
A bounded science API verifier reads the private object and checks exact SHA-256
and byte size. Under the job row lock, the API rechecks expiry using wall-clock time,
then commits artifact metadata, SUCCEEDED state and the progress event together.
Failed, cancelled and stale attempts cannot expose a manifest through public APIs.
Unpublished staged bytes remain private and retained; cleanup is a future explicit
retention policy. No persistent volume or original input is deleted.

Public routes require project membership. Writes require a writer identity and
membership; reviewer access is read-only. Submission uses project-scoped idempotency
keys and a canonical request hash; conflicting reuse returns 409. Limits: eight
READY datasets, 512 KiB input snapshot, 600 KiB staged manifest, 20 active jobs per
project, 100 jobs/events per page/replay, one active attempt per consumer. Sources
are read in 64 KiB windows and bounded to each upload's existing 32 MiB limit.

`INPUT_AUDIT 1.0.0` verifies SYNTHETIC original bytes and publishes reproducibility
metadata only. It accepts an empty config and an immutable active project AOI
version. REAL projects and unimplemented scientific algorithms are rejected. Unit,
QA, timestamps, resolution and source hashes remain in the snapshot. Review stays
PENDING even when orchestration succeeds. This diagnostic generates no thermal,
causal, exposure or intervention result. Later tasks must register actual algorithms
and extend the manifest, including their software/configuration requirements.

The worker starts/stops with the FastAPI lifespan, following its
[lifespan documentation](https://fastapi.tiangolo.com/advanced/events/). Readiness
includes a living consumer thread with recent authenticated control-plane contact,
alongside database/cache/storage probes. Scientific functional readiness stays false.
SSE replays up to 100 durable events and closes; reconnect with Last-Event-ID.
The UI uses bounded three-second polling, cancellation and manifest inspection as
the fallback. Failed requests retain an idempotency key for safe submission retry.

Manual protocol tests stop only the project worker, create synthetic inputs, and
advance only their own operational lease/retry timestamps. Restart acceptance then
starts the real consumer and checks recovery of the interrupted synthetic attempt.
The isolated integration harness performs the same flow on its own retained volumes.
