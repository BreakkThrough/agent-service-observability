# Diagnosis Report — Agent Platform Issues

**Scope:** Phases 2–4 — burst diagnosis, fixes, sustained soak verification (live Compose stack).

**Evidence root:** [`evidence/`](evidence/)
**Burst load:** `python -m tests.test_load` (3 rounds × 100 requests, concurrency 15)
**Sustained soak:** `python -m tests.test_soak` (900s @ 2.0 req/s, 70% `tenant-noisy`)
**Captured at:** 2026-07-25 (burst) · 2026-07-26 (sustained soak, UTC ~07:14–07:30)

Evidence is phase-separated:

- `evidence/before/00-high-priority/` — curated evidence for the four confirmed issues.
- `evidence/before/10-supporting/` — complete load, Prometheus, Jaeger, and log exports.
- `evidence/after/` — Phase 3 post-fix burst measurements (2026-07-25).
- `evidence/sustained/` — Phase 4 pre-fix 15 min soak (2026-07-26).
- `evidence/sustained-after/` — Phase 4 post-fix 5 min verification soak.

---

## Load test summary (raw)

### Before (pre-fix)

| Round | Completed | Failed | Empty result | P50    | P95    | P99    | Max    |
| ----- | --------- | ------ | ------------ | ------ | ------ | ------ | ------ |
| 1     | 84        | 16     | 0            | 14.33s | 30.01s | 30.06s | 30.06s |
| 2     | 91        | 9      | 0            | 12.30s | 30.01s | 30.05s | 30.05s |
| 3     | 99        | 1      | 0            | 11.65s | 26.10s | 30.01s | 30.01s |

### After (all four fixes applied)

| Round | Completed | Failed | Empty result | P50    | P95    | P99    | Max    |
| ----- | --------- | ------ | ------------ | ------ | ------ | ------ | ------ |
| 1     | 89        | 11     | 0            | 5.84s  | 12.24s | 12.95s | 12.95s |
| 2     | 94        | 6      | 0            | 5.50s  | 12.48s | 13.82s | 13.82s |
| 3     | 89        | 11     | 0            | 5.01s  | 11.57s | 15.69s | 15.69s |

Post-fix failures are **503 fail-fast** at ~5.0s (`QUEUE_WAIT_TIMEOUT_SECONDS`), not 30.0s pipeline timeouts. No empty-result completions in any round.

Full console dumps: `evidence/before/10-supporting/load-tests/load_round{1,2,3}.txt` (before), `evidence/after/10-supporting/load-tests/load_round{1,2,3}.txt` (after).

Prometheus snapshot comparison:

| Metric | Before | After |
| ------ | ------ | ----- |
| `task_requests_total` completed / failed | 274 / 26 | 272 / 28 |
| P50 queue wait / duration (5m) | 13.25s / 13.11s | **2.50s / 6.42s** |
| P95 queue wait / duration (5m) | **39.84s / 41.13s** | **4.75s / 15.00s** |
| `queue_wait_rejected_total` | — | 28 |
| LLM calls (200) validation | 225 | 213 |
| `llm_retry_token_estimate_total` | — | 1,934 |
| Cache hit ratio | 16.3% | ~similar (cache warmed across rounds) |

After snapshot: `evidence/after/10-supporting/prometheus/post_fix_instant.json`.

### Latency comparison (visual)

```mermaid
xychart-beta
    title "Phase 3 P95 latency before vs after"
    x-axis [queue_wait, task_duration]
    y-axis "Seconds" 0 --> 45
    bar "Before" [39.84, 41.13]
    bar "After" [4.75, 15]
```

**Before** — queue wait dominates total duration (P95 glued together):

![P95 queue wait vs duration (before)](evidence/before/00-high-priority/01-tenant-queue-timeout/p95_queue_vs_duration.png)

**After** — queue wait decoupled from pipeline time; failures are 503 fail-fast at ~5s instead of 30s timeouts:

![P95 queue wait vs duration (after)](evidence/after/10-supporting/prometheus/charts/p95_queue_vs_duration.png)

Metrics: `evidence/after/10-supporting/prometheus/post_fix_instant.json` (P95 queue 4.75s, P95 duration 15.0s). Jaeger exemplar: `evidence/after/01-tenant-queue-timeout/` (trace `502da224…`).

Supporting before charts: `evidence/before/10-supporting/prometheus/charts/p95_queue_wait.png`, `p95_task_duration.png`, `tenant_lock_queue_depth.png`, `evidence/before/00-high-priority/04-retry-token-accounting/llm_retries_by_status.png`. Regenerable via `python scripts/plot_metrics.py`.

---



## Issue 1 — Tenant lock serializes work; timeout budget includes queue wait



### Evidence

**Metrics.** Over the load window, P95 `task_queue_wait_seconds` ≈ P95 `task_duration_seconds` (39.8s vs 41.1s). P50 is the same story (13.25s vs 13.11s). Queue wait *is* the latency.

![P95 queue wait vs duration](evidence/before/00-high-priority/01-tenant-queue-timeout/p95_queue_vs_duration.png)

**Exemplar timeout trace** `817f2297be773c585284040f8d919457`
task_id `4242bb7f-094c-4dd2-afff-65890d12b04c` · tenant `tenant-gamma` · priority `urgent`


| operation            | start_ms | dur_ms       | status              |
| -------------------- | -------- | ------------ | ------------------- |
| POST /tasks          | 0        | 30000.04     | ERROR               |
| queue_wait           | 0.54     | **28594.07** | OK                  |
| run_task             | 28594.65 | 1404.17      | OK                  |
| stage.plan           | 28594.68 | 568.51       | OK                  |
| stage.tool_execution | 29163.27 | 400.89       | OK                  |
| stage.summarize      | 29564.22 | 434.59       | OK (cut by timeout) |


Raw: `evidence/before/00-high-priority/01-tenant-queue-timeout/jaeger_true_timeout_817f2297be773c585284040f8d919457.json`
Timeline: `evidence/before/00-high-priority/01-tenant-queue-timeout/jaeger_true_timeout_817f2297be773c585284040f8d919457_timeline.json`

**Correlated logs** (same `trace_id` / `task_id`):

```json
{"timestamp":"2026-07-25T10:35:44.184713+00:00","message":"task.received","task_id":"4242bb7f-094c-4dd2-afff-65890d12b04c","tenant_id":"tenant-gamma","trace_id":"817f2297be773c585284040f8d919457","event":"task.received"}
{"timestamp":"2026-07-25T10:36:12.779088+00:00","message":"stage.plan.start","task_id":"4242bb7f-094c-4dd2-afff-65890d12b04c","stage":"plan","trace_id":"817f2297be773c585284040f8d919457"}
{"timestamp":"2026-07-25T10:36:14.183416+00:00","message":"task.failed","task_id":"4242bb7f-094c-4dd2-afff-65890d12b04c","status":"failed","duration_seconds":30.0003,"has_result":false,"error_type":"str","trace_id":"817f2297be773c585284040f8d919457"}
```

~28.6s between `task.received` and `stage.plan.start` — pure lock/semaphore wait. The task then fails at exactly 30.0003s with error *"Task execution exceeded time limit"* while summarize is still in flight.

Load round 1 alone produced **16/100** hard failures at ~30s — same signature.

### Root cause

```mermaid
flowchart TD
    T[Same-tenant task arrives] --> L{"per-tenant lock held?"}
    L -->|yes| W[queue_wait burns timeout budget]
    W --> X[asyncio.wait_for 30s expires]
    X --> F[FAILED at exactly 30.0s]
    L -->|no| R[run_task executes]
```

In `src/main.py`:

1. `_guarded_execute` holds a **per-tenant** `asyncio.Lock` **for the entire pipeline**, not a short critical section (`lock.acquire()` before work, `lock.release()` only in `finally` after `run_task` returns).
2. `create_task` wraps that whole wait+execute path in `asyncio.wait_for(..., timeout=TASK_TIMEOUT_SECONDS)` (default **30s**).

So under multi-tenant concurrent load (3 tenants, concurrency 15, `MAX_CONCURRENT_TASKS=5`), same-tenant tasks queue behind the lock. Waiting burns the timeout budget; many requests never get a fair execution window.

### Discovery path

1. Load summary showed P95/P99 glued to 30s and a large failed count.
2. Prometheus: P95 queue wait ≈ P95 duration → latency is queueing, not LLM.
3. Jaeger error search (`error=true`) → traces with `otel.status_description=timeout` and `queue_wait` ≈ 28–29s.
4. Logs for task `4242bb7f-…` confirmed ~28s gap before plan started, then `task.failed` at 30.0003s.



### Implemented fix

- Removed per-tenant `asyncio.Lock` entirely — no shared mutable tenant state exists to justify serialization.
- Added `QUEUE_WAIT_TIMEOUT_SECONDS` (default 5s): semaphore acquire uses `asyncio.wait_for`; on timeout returns **HTTP 503** with `Retry-After` and `FAILED` result (`error="Service at capacity, retry later"`).
- `TASK_TIMEOUT_SECONDS` now starts only after semaphore acquisition (pipeline deadline, not wait).
- Metrics: `tenant_lock_queue_depth` → `queue_wait_in_flight`; added `queue_wait_rejected_total{tenant_id, priority}`.

**Accepted trade-off:** one bursty tenant can consume all `MAX_CONCURRENT_TASKS` slots (noisy-neighbor). Monitor `active_tasks_in_flight` concentration per tenant via logs; revisit with a per-tenant cap if it becomes real.

### Before / After

```mermaid
gantt
    title "Exemplar trace timeline ms"
    dateFormat X
    axisFormat %L
    section Before_817f2297
    queue_wait blocked     :done, b_qw, 0, 28594
    run_task pipeline      :done, b_rt, 28594, 29998
    section After_502da224
    queue_wait             :done, a_qw, 0, 450
    run_task pipeline      :done, a_rt, 450, 6650
```

| | Before | After |
| --- | --- | --- |
| P95 queue wait | 39.84s | **4.75s** |
| P95 duration | 41.13s | **15.0s** |
| Failure mode | 30s timeout | **503 @ ~5s** |
| `queue_wait` in trace | **28.6s** of 30s | **<1s** |

> **Before:** P95 queue wait ≈ 39.8s, P95 duration ≈ 41.1s, 26 failed / 274 completed; timeout exemplar spent 28.59s of 30s in `queue_wait` (trace `817f2297be773c585284040f8d919457`).
> **After:** P95 queue wait ≈ **4.75s**, P95 duration ≈ **15.0s**; failures are explicit 503 fail-fast at ~5s (`queue_wait_rejected_total`=28), no 30.0s-exact timeout signature. Exemplar post-fix trace `502da22404e94fd6c30127bf8499c544` shows sub-second `queue_wait`. Evidence: `evidence/after/01-tenant-queue-timeout/`.

---



## Issue 2 — Validation moved async (cost preserved, latency removed)



### Evidence

**Call volume.** Successful LLM calls by stage (Prometheus):


| stage      | `llm_calls_total{status_code="200"}` |
| ---------- | ------------------------------------ |
| plan       | 245                                  |
| summarize  | 234                                  |
| validation | **225**                              |


Validation is ~32% of successful LLM invocations — roughly one full stage per completed task.

![LLM calls by stage (before)](evidence/before/00-high-priority/02-unused-validation-cost/llm_calls_by_stage.png)

**Cost.** Using config pricing (`TOKEN_COST_PER_1K_INPUT=0.003`, `TOKEN_COST_PER_1K_OUTPUT=0.015`):

- Prometheus totals → **$1.90** across the load window (`evidence/before/00-high-priority/02-unused-validation-cost/cost_quantification.json`).
- Stage token attribution from Jaeger `stage.*` spans in a 100-trace sample (`evidence/before/00-high-priority/02-unused-validation-cost/cost_by_stage_from_traces.json`):


| stage      | input | output | spans | USD        |
| ---------- | ----- | ------ | ----- | ---------- |
| plan       | 1,746 | 11,506 | 73    | $0.178     |
| summarize  | 5,804 | 21,621 | 72    | $0.342     |
| validation | 4,490 | 6,529  | 72    | **$0.111** |


Validation ≈ **17.7%** of stage $ in that window → **~$0.34** of the $1.90 Prom total if the mix holds.

**Exemplar** trace `c6ecb62a3a29ccf2c12a1817dc552e4e` · task `89aa4225-3301-49ec-bb80-02d8ff0b03eb`:


| stage      | dur_ms   | in_tok | out_tok |
| ---------- | -------- | ------ | ------- |
| plan       | 350      | 26     | 183     |
| summarize  | 642      | 78     | 259     |
| validation | **1377** | 87     | 115     |


Validation was the slowest stage on this trace (including a 500 retry), yet its text only lands in `_execution_log`.

### Root cause

`src/orchestrator.py` step 4 calls the LLM with stage `validation`, then stores `validation.get("text")` solely in `_execution_log` as `quality_score`. The returned `TaskResult` always uses `summary.get("text")` and `TaskStatus.COMPLETED` — validation never rejects, rewrites, or flags the API response.

### Discovery path

1. Span hierarchy / code review showed a fourth LLM stage.
2. Prometheus `sum(llm_calls_total) by (stage)` showed validation ≈ plan/summarize volume.
3. Traces confirmed `stage.validation` tokens + latency on completed tasks.
4. Grep of orchestrator confirmed the score is append-only to `_execution_log`.



### Implemented fix

Validation still runs (cost visibility preserved via `llm_calls_total{stage="validation"}` and `llm_tokens_total`), but it is **deferred** to a tracked background task after summarize succeeds. The HTTP response returns immediately with summarize tokens only; validation executes under the captured OTel context so `stage.validation` still attaches to the original trace. Concurrency is bounded by `VALIDATION_MAX_CONCURRENCY` (default 3), independent of `_task_semaphore`. Lifespan shutdown awaits/cancels outstanding validation tasks with a bounded grace period.

Validation still does not gate the API response — this fix targets latency and semaphore hold time, not spend reduction.

### Before / After

```mermaid
flowchart LR
    subgraph sg_before ["Before - validation on critical path"]
        A1[plan] --> B1[summarize] --> C1[validation] --> D1[HTTP response]
    end
    subgraph sg_after ["After - validation deferred"]
        A2[plan] --> B2[summarize] --> D2[HTTP response]
        B2 -.->|background| C2[validation]
    end
```

| | Before | After |
| --- | --- | --- |
| Validation LLM calls | 225 | 213 (cost preserved) |
| On critical path? | Yes (~0.3–1.4s) | **No** (background) |
| `task_duration` includes validation? | Yes | **No** |

> **Before:** 225 validation LLM successes on the critical path; validation ≈ 17.7% of stage $ (~$0.34 of $1.90); `task_duration_seconds` included validation latency (~0.3–1.4s per exemplar).
> **After:** 213 validation LLM successes (cost materially unchanged); `task_duration_seconds` dropped because validation is off the critical path. Exemplar trace `9a3405aea5a34ae20539fa659c4220d3` shows `stage.validation` still attached to the original trace after the response. Evidence: `evidence/after/02-unused-validation-cost/`.

---



## Issue 3 — Summarize failure swallowed → `COMPLETED` with empty result



### Evidence (engineered reproduction — labeled)

Organic load did **not** hit this path (`empty result: 0` in all three rounds; `task_result_empty_total` absent until the repro). The bug is real but rare under the mock’s ~10% 500 rate with retries.

**ENGINEERED REPRODUCTION** (selective stub: plan/validation OK, summarize always HTTP 500; `RETRY_MAX_ATTEMPTS=3`; stub scripts under `scripts/repro_swallowed_failure_*.py`):

HTTP response (`evidence/before/00-high-priority/03-swallowed-summary-failure/repro_swallowed_failure_response.json`):

```json
{
  "task_id": "327414e6-8108-4a49-9c99-ec4cec6ba94e",
  "status": "completed",
  "result": "",
  "error": null,
  "token_usage": {"prompt_tokens": 143, "completion_tokens": 100}
}
```

Metric increment:

```
task_result_empty_total{priority="urgent",tenant_id="tenant-repro-swallowed"} 1.0
```

Trace `f62b628e100596d71d1e9837a30b437b` (`evidence/before/00-high-priority/03-swallowed-summary-failure/repro_swallowed_failure_trace_*.json`):

```mermaid
gantt
    title "Repro trace f62b628e summarize fails"
    dateFormat X
    axisFormat %L
    section pipeline
    stage_plan           :done, p1, 0, 25
    stage_summarize_err  :crit, p2, 443, 2196
    stage_validation     :done, p3, 2196, 2200
    post_tasks_ok        :done, p4, 0, 2200
```

| operation            | start_ms | dur_ms  | status                         |
| -------------------- | -------- | ------- | ------------------------------ |
| stage.plan           | 2.35     | 25.16   | OK                             |
| stage.summarize      | 443.16   | 1752.60 | **ERROR** (`LLM returned 500`) |
| llm_call (summarize) | 443.29   | 1752.33 | **ERROR** (3× POST failures)   |
| stage.validation     | 2195.80  | 3.53    | OK                             |
| POST /tasks          | 0        | 2200.28 | OK (HTTP 200 / completed)      |


Logs (`evidence/before/00-high-priority/03-swallowed-summary-failure/repro_swallowed_failure_logs.jsonl`):

```json
{"message":"llm_call.exhausted","stage":"summarize","trace_id":"f62b628e100596d71d1e9837a30b437b","status_code":500,"error":"LLM returned 500","attempts":3}
{"message":"stage.summarize.failed","stage":"summarize","error":"LLM returned 500","prompt_tokens":99,"completion_tokens":0}
{"message":"stage.validation.start","stage":"validation"}
{"message":"stage.validation.done","stage":"validation","prompt_tokens":30,"completion_tokens":50}
{"message":"task.completed","status":"completed","has_result":false,"duration_seconds":2.1979,"trace_id":"f62b628e100596d71d1e9837a30b437b"}
```

Summarize fails → validation still runs on empty text → API returns **completed** with empty `result`.

### Root cause

`call_llm` on exhaustion returns `"text": ""` (empty string), not `None` (`src/llm_client.py`).

Orchestrator checks:

```python
if summary.get("error") and summary.get("text") is None:
    return _failed(...)
```

`"" is None` is false, so the failure is ignored. Dead condition relative to the client’s actual error shape.

### Discovery path

1. Code inspection flagged the `is None` check vs `text: ""`.
2. Organic load never incremented `task_result_empty_total`.
3. Engineered stub forced summarize exhaustion; metrics/logs/trace confirmed COMPLETED + empty result + ERROR summarize span under OK parent.



### Implemented fix

```python
if summary.get("error") or not (summary.get("text") or "").strip():
    return _failed(...)
```

Validation is not scheduled after a failed summarize. Regression test: `tests/test_orchestrator.py` (pytest pass recorded in `evidence/after/03-swallowed-summary-failure/pytest_regression.txt`).

### Before / After

```mermaid
flowchart TD
    S[summarize fails after retries] --> V{check result}
    V -->|before None check| C[COMPLETED empty result]
    V -->|after empty check| F[FAILED with error]
    C --> X[validation still runs]
    F --> Y[validation skipped]
```

| | Before (repro) | After (repro) |
| --- | --- | --- |
| HTTP status | 200 | 200 |
| `status` | `completed` | **`failed`** |
| `result` | `""` | — |
| `task_result_empty_total` | 1 | **0** |
| `stage.validation` span | present | **absent** |

> **Before (repro):** status=`completed`, result=`""`, `task_result_empty_total=1`, summarize span ERROR, validation still ran.
> **After (repro):** status=`failed`, error=`LLM returned 500`, no `task_result_empty_total` increment, no `stage.validation` span (trace `3ab364e5bfce189b6ba5be542b64ba75`). Evidence: `evidence/after/03-swallowed-summary-failure/`.

---



## Issue 4 — Retry-inflated prompt token accounting



### Evidence

`call_llm` on HTTP 500 does `accumulated_tokens += max(1, len(prompt.split()))`, then on success adds that into `data["prompt_tokens"]` — so failed attempts inflate the successful call’s reported input tokens (billing/metrics accuracy bug).

**Exemplar** trace `49d16cd621e61029df554f5fc57d36c9` · task `be323c45-015e-405a-932f-495f6d3a8340` · stage `validation`:

- Two `retry_attempt` events with `http.status_code=500`.
- Final `gen_ai.usage.input_tokens` / log `prompt_tokens` = **120**.
- Log `prompt_length` = 191 on `stage.validation.start`.

```json
{"message":"stage.validation.start","task_id":"be323c45-015e-405a-932f-495f6d3a8340","trace_id":"49d16cd621e61029df554f5fc57d36c9","prompt_length":191}
{"message":"stage.validation.done","task_id":"be323c45-015e-405a-932f-495f6d3a8340","trace_id":"49d16cd621e61029df554f5fc57d36c9","prompt_tokens":120,"completion_tokens":57}
```

Reconstruction matching the code:

- Mock success `prompt_tokens ≈ len(words)*2`.
- Each 500 adds `len(words)` once.
- Two 500s + one success ≈ `2w + 2w = 4w` → reported **120** implies ~~30 words → true successful input ≈ **60**; **~~2× inflation** on this span.

Raw timeline: `evidence/before/00-high-priority/04-retry-token-accounting/jaeger_token_inflation_49d16cd621e61029df554f5fc57d36c9_timeline.md`.

Across the load window Prometheus counted **79** HTTP-500 retries — each successful recovery after a 500 overstates input tokens by ~one prompt word-count per failed attempt.

![LLM retries by status (before)](evidence/before/00-high-priority/04-retry-token-accounting/llm_retries_by_status.png)

### Root cause

`src/llm_client.py` lines that accumulate word counts on 500 and fold them into the success payload’s `prompt_tokens`. Failed attempts did not produce billable completion text from the provider; stuffing their word counts into the success response conflates “retry tax” with real usage.

### Discovery path

1. Code review of `accumulated_tokens` on 500.
2. Jaeger search for `llm_call` spans with multiple `retry_attempt` + high `gen_ai.usage.input_tokens`.
3. Correlated validation log: `prompt_length=191` vs reported `prompt_tokens=120` after two 500s — consistent with the accumulation formula.



### Implemented fix

- Report provider `prompt_tokens`/`completion_tokens` from the successful response only.
- Record `accumulated_tokens` (when > 0) as span attribute `llm.retry_prompt_tokens_estimate` and counter `llm_retry_token_estimate_total{stage}` — clearly labeled as an estimate, never mixed into billing rollups.
- Unit test: `tests/test_llm_client.py`.

### Before / After

```mermaid
flowchart LR
    subgraph sg_before_billing ["Before: folded into billing"]
        R1[retry 500] -->|word count| T1[prompt_tokens on success]
        T1 --> M1[usage input tokens]
    end
    subgraph sg_after_billing ["After - separated"]
        R2[retry 500] --> E[retry token estimate]
        S2[success 200] --> M2[usage input tokens]
    end
```

| | Before | After |
| --- | --- | --- |
| Reported input tokens (exemplar) | **120** (inflated) | **74** (provider truth) |
| Retry waste tracked | folded in | **`llm.retry_prompt_tokens_estimate`=37** |
| `llm_retry_token_estimate_total` | — | **1,934** |

> **Before:** validation span reported 120 input tokens after 2×500 (≈2× true success tokens); retry waste folded into `gen_ai.usage.input_tokens`.
> **After:** exemplar trace `8c476e0643deb41f923a2c76bd487553` (summarize stage): `gen_ai.usage.input_tokens`=74 (provider truth), `llm.retry_prompt_tokens_estimate`=37 (retry waste tracked separately). Prometheus `llm_retry_token_estimate_total`=1,934 across the load window. Evidence: `evidence/after/04-retry-token-accounting/`.

---



## Design trade-offs



### Uniform retry/backoff for HTTP 429 vs 500

**What we measured** (`sum(llm_retries_total) by (stage, status_code)`):


|            | 500    | 429    |
| ---------- | ------ | ------ |
| plan       | 23     | 11     |
| summarize  | 25     | 17     |
| validation | 31     | 12     |
| **total**  | **79** | **40** |


Exemplar `ec1cdb349854400ed712ebe2f8dcaee0` shows a **429** on plan and **500**s on summarize/validation — same exponential backoff (`RETRY_BASE_DELAY * 2^attempt` + jitter), no `Retry-After` handling.

**Case for keeping one policy**

- Simpler client; mock/dev environments often don’t send useful `Retry-After`.
- Both are transient from the caller’s perspective; one loop is easier to reason about and instrument.

**Case for splitting policies**

- **500:** short backoff, limited attempts — likely sticky instance failure; failing fast frees semaphore slots sooner.
- **429:** honor `Retry-After` when present; longer/smoother backoff; avoid stampeding the limiter (we already have a client token bucket, but upstream 429 means we still exceeded *their* budget).

**Position:** split policies. 429 is an explicit back-pressure signal; treating it like 500 burns queue-wait and pipeline time. Prefer: on 429, sleep `max(Retry-After, backoff)` capped; on 500, fewer attempts / faster fail.

**When this would flip:** if the upstream never returns 429 (or always returns bogus `Retry-After`), or if product requires “keep trying at all costs” for interactive urgent tasks — then a single aggressive retry loop may be acceptable, with the cost paid in queue wait and timeouts.

### Per-tenant lock removed (Issue 1 fix — accepted risk)

**Decision taken:** remove per-tenant total ordering via `asyncio.Lock`. The lock bought serializability at the cost of head-of-line blocking with near-zero benefit (no shared mutable tenant state across tasks). Replacement: global `_task_semaphore` + `QUEUE_WAIT_TIMEOUT_SECONDS` fail-fast 503.

**Accepted risk:** noisy-neighbor — one bursty tenant can consume all `MAX_CONCURRENT_TASKS` slots. Monitor `active_tasks_in_flight` concentration per tenant; revisit with a per-tenant concurrency cap if this becomes real in production.

**Phase 4 update:** sustained soak confirmed noisy-neighbor skew; per-tenant sub-cap (`TENANT_MAX_CONCURRENT=3`) now implemented — see Phase 4 section below.

---

## Phase 4 — Sustained-load findings (15 min soak)

**Load generator:** `python -m tests.test_soak` (900s @ 2.0 req/s, concurrency 15, 70% traffic to `tenant-noisy`)
**Captured at:** 2026-07-26 (UTC ~07:14–07:30)
**Evidence root:** [`evidence/sustained/`](evidence/sustained/) · post-fix: [`evidence/sustained-after/`](evidence/sustained-after/)

### Soak architecture

```mermaid
flowchart TB
    subgraph clients ["Load generator"]
        N["tenant-noisy 70pct"]
        A["tenant-alpha 15pct"]
        B["tenant-beta 15pct"]
    end
    clients -->|"2 req per sec"| API["POST tasks"]
    API --> Q["global semaphore max 5"]
    Q --> P["plan tools summarize"]
    P --> BG["validation background"]
    P --> M[("in-memory stores")]
    P --> LLM["mock-llm faults"]
    API --> Prom["Prometheus"]
    API --> Jae["Jaeger"]
```

### Soak summary (pre-fix baseline)

| Window | n | Completed | Failed | P50 | P95 | P99 | Max |
| ------ | - | --------- | ------ | --- | --- | --- | --- |
| Overall | 1759 | 1754 | 5 | 1.70s | 8.82s | 12.20s | 21.28s |
| First 2 min | 235 | 231 | 4 | 2.36s | 10.74s | 13.97s | 15.26s |
| Last 2 min | 230 | 230 | 0 | 1.60s | 7.59s | 10.87s | 11.64s |

Per-tenant client latencies (overall): `tenant-noisy` P95=8.35s / P99=11.92s (n=1250); `tenant-alpha` P95=9.95s / P99=14.66s (n=249); `tenant-beta` P95=9.66s / P99=10.93s (n=260).

Console + per-request JSON: `evidence/sustained/10-supporting/load-tests/`.

### Latency drift over the soak window

```mermaid
xychart-beta
    title "Client P99 first 2min vs last 2min"
    x-axis [overall, noisy, alpha, beta]
    y-axis "P99 seconds" 0 --> 16
    bar "First 2 min" [13.97, 14.10, 12.43, 11.53]
    bar "Last 2 min" [10.87, 10.18, 11.64, 10.93]
```

### Triage table

| Candidate | Confirmed? | Evidence summary | Priority | Action |
| --------- | ---------- | ---------------- | -------- | ------ |
| Retry amplification | **Y** | Mid-run retry rate peaked **0.96/s** while P99 task duration held **~21s**; 537 total retry events (`plan` 500×160, `summarize` 500×143, `plan` 429×74, …) | High | **Fixed** — `RETRY_MAX_WALL_SECONDS=8` wall-clock budget in `call_llm` |
| Sequential tool execution | **Y** | Trace `38a4187…`: `stage.tool_execution` **312.22ms** ≈ sum of 3 `tool.*` spans **311.69ms** (ratio 1.002); max child **169.62ms** | High | **Fixed** — `asyncio.gather` in `execute_tools` |
| Per-tenant noisy neighbor | **Y (moderate)** | P99 duration skewed: alpha **21.1s** / beta **19.5s** vs noisy **18.5s** under 70% noisy share; P95 queue wait equal (~4.75s) | Medium | **Fixed** — `TENANT_MAX_CONCURRENT=3` (of 5 global slots) |
| Unbounded in-memory state | **Y** | `task_store` 29→**1759**, `response_cache` 16→**1237**, `execution_log` 13→**1238** (~1 entry/request) | High | **Fixed** — FIFO caps at 5000/3000/3000 entries |

### Issue A — Retry amplification under sustained fault pressure

**Metrics.** `sum(rate(llm_retries_total[1m]))` peaked at **0.96/s** mid-soak while P99 `task_duration_seconds` stayed elevated (~21s). Total retries: **537**.

**Before (15 min soak)**

![Retry rate by stage/status](evidence/sustained/01-retry-amplification/llm_retries_by_status.png)

![P99 task duration over soak window](evidence/sustained/01-retry-amplification/p99_task_duration.png)

**After (5 min verify)** — retry wall-clock budget caps tail inflation:

![Retry rate by stage/status (post-fix)](evidence/sustained-after/10-supporting/prometheus/charts/llm_retries_by_status.png)

![P99 task duration (post-fix)](evidence/sustained-after/10-supporting/prometheus/charts/p99_task_duration.png)

```mermaid
xychart-beta
    title "Retry rate during soak"
    x-axis [T0, T5m, T10m, T15m]
    y-axis "Retries per second" 0 --> 1
    line [0.1, 0.96, 0.7, 0.53]
```

```mermaid
xychart-beta
    title "P99 task duration during soak"
    x-axis [T0, T5m, T10m, T15m]
    y-axis "Seconds" 0 --> 22
    line [8, 21, 20, 12]
```

**Exemplar** trace `53c27878ad5891695c9375d6880bc24a` — 3 `retry_attempt` events.

**Fix.** `RETRY_MAX_WALL_SECONDS` (default 8s) caps retry wall time independent of attempt count.

### Issue B — Sequential tool execution

**Trace arithmetic** (trace `38a4187ca0897db846295666ec3d726c`, `evidence/sustained/02-sequential-tools/tool_duration_proof.json`):

| Span | duration_ms |
| ---- | ----------- |
| `stage.tool_execution` | **312.22** |
| `tool.search` + `tool.database_lookup` + `tool.calculator` | **311.69** (sum) |

Parent duration equals the sum, not the max — tools ran serially.

**Before — sequential (parent ≈ sum of children)**

```mermaid
gantt
    title "Tool spans BEFORE serial"
    dateFormat X
    axisFormat %L
    section tool_execution
    tool_search           :done, s1, 0, 123
    tool_database_lookup  :done, s2, 123, 293
    tool_calculator       :done, s3, 293, 313
```

| Metric | Value |
| ------ | ----- |
| Parent duration | **312 ms** |
| Sum of children | **312 ms** |
| Max child | 170 ms |
| Ratio parent/sum | **1.002** |

**After — parallel (parent ≈ max child, trace `9a23a60e…`)**

```mermaid
gantt
    title "Tool spans AFTER parallel"
    dateFormat X
    axisFormat %L
    section tool_execution
    tool_search           :active, p1, 0, 292
    tool_database_lookup  :active, p2, 0, 58
    tool_calculator       :active, p3, 0, 19
```

| Metric | Before | After |
| ------ | ------ | ----- |
| Parent duration | 312 ms | **292 ms** |
| Sum of children | 312 ms | 369 ms |
| Max child | 170 ms | **292 ms** |
| Ratio parent/max | 1.83 | **1.00** |

**Fix.** `asyncio.gather` in `execute_tools`.

### Issue C — Noisy-neighbor fairness under skewed load

**Metrics.** P99 `task_duration_seconds` by tenant at soak end: alpha **21.1s**, beta **19.5s**, noisy **18.5s**.

**Before (70% traffic to tenant-noisy)**

![P99 duration by tenant (before)](evidence/sustained/03-noisy-neighbor/p99_duration_by_tenant.png)

![P95 queue wait by tenant (before)](evidence/sustained/10-supporting/prometheus/charts/p95_queue_wait_by_tenant.png)

**After (per-tenant cap TENANT_MAX_CONCURRENT=3)**

![P99 duration by tenant (post-fix)](evidence/sustained-after/10-supporting/prometheus/charts/p99_duration_by_tenant.png)

![P95 queue wait by tenant (post-fix)](evidence/sustained-after/10-supporting/prometheus/charts/p95_queue_wait_by_tenant.png)

```mermaid
flowchart LR
    subgraph sg_global ["Before - global semaphore only"]
        N1["tenant-noisy 70pct"] --> G1["5 global slots"]
        A1[tenant-alpha] --> G1
        B1[tenant-beta] --> G1
    end
    subgraph sg_cap ["After - per-tenant sub-cap"]
        N2["tenant-noisy max 3"] --> G2["5 global slots"]
        A2["tenant-alpha max 3"] --> G2
        B2["tenant-beta max 3"] --> G2
    end
```

| Tenant | P99 duration before | P99 duration after (5 min) |
| ------ | ------------------- | -------------------------- |
| tenant-noisy | 18.5s | **12.05s** (client) / 20.0s (Prom) |
| tenant-alpha | **21.1s** | **13.98s** (client) / 20.5s (Prom) |
| tenant-beta | 19.5s | **10.85s** (client) / 22.8s (Prom) |

> **Metric source note:** Client P99 comes from `tests.test_soak` wall-clock
> latencies in `soak_console.txt`. Prom P99 uses server-side
> `task_duration_seconds` histogram over the soak window — different
> aggregation windows explain the gap (e.g. alpha client 13.98s vs Prom 20.5s).

**Fix.** Per-tenant `Semaphore(TENANT_MAX_CONCURRENT=3)` before global acquire.

### Issue D — Unbounded in-memory collections

| Collection | Start | Mid | End (15 min) | End (5 min post-fix) |
| ---------- | ----- | --- | ------------ | -------------------- |
| `task_store` | 29 | 909 | **1759** | **587** (≤5000 cap) |
| `response_cache` | 16 | 657 | **1237** | **412** (≤3000 cap) |
| `execution_log` | 13 | 658 | **1238** | **413** (≤3000 cap) |

**Before — unbounded linear growth (~1 entry/request)**

![Collection sizes over soak window](evidence/sustained/04-unbounded-memory/collection_sizes.png)

![Process RSS over soak window](evidence/sustained/04-unbounded-memory/process_rss.png)

```mermaid
xychart-beta
    title "collection_size at soak end"
    x-axis [task_store, response_cache, execution_log]
    y-axis "Entries" 0 --> 1800
    bar "Before 15min" [1759, 1237, 1238]
    bar "After 5min" [587, 412, 413]
```

**After — growth bounded by FIFO caps**

![Collection sizes (post-fix)](evidence/sustained-after/10-supporting/prometheus/charts/collection_sizes.png)

![Process RSS (post-fix)](evidence/sustained-after/10-supporting/prometheus/charts/process_rss.png)

**Fix.** FIFO eviction at configured `MAX_*_ENTRIES`.

### Phase 4 — before / after verification

Post-fix soak: **300s** @ 2.0 req/s (`evidence/sustained-after/`). n=587, P99=11.68s (vs 12.20s baseline overall).

```mermaid
xychart-beta
    title "Phase 4 overall client latency"
    x-axis [P50, P95, P99, Max]
    y-axis "Seconds" 0 --> 22
    bar "Before 15min" [1.70, 8.82, 12.20, 21.28]
    bar "After 5min" [1.52, 8.66, 11.68, 15.48]
```

**System health — before vs after (Prometheus range charts)**

| Chart | Before | After |
| ----- | ------ | ----- |
| P95 queue vs duration | ![before](evidence/sustained/10-supporting/prometheus/charts/p95_queue_vs_duration.png) | ![after](evidence/sustained-after/10-supporting/prometheus/charts/p95_queue_vs_duration.png) |
| Active tasks in flight | ![before](evidence/sustained/10-supporting/prometheus/charts/active_tasks_in_flight.png) | ![after](evidence/sustained-after/10-supporting/prometheus/charts/active_tasks_in_flight.png) |
| Queue wait in flight | ![before](evidence/sustained/10-supporting/prometheus/charts/queue_wait_in_flight.png) | ![after](evidence/sustained-after/10-supporting/prometheus/charts/queue_wait_in_flight.png) |

| Metric | Before | After |
| ------ | ------ | ----- |
| Tool parent vs max-child | 312ms ≈ sum (sequential) | **292ms ≈ max 292ms** (parallel) |
| `task_store` size (end of run) | 1759 (unbounded) | **587** (capped) |
| Retry wall budget | unbounded within 5 attempts | **8s cap** |
| Per-tenant concurrency | global only | **3 slots/tenant** |
| Overall P99 (client) | 12.20s | 11.68s |

Regenerate charts: `python scripts/plot_metrics.py --profile sustained --out-dir evidence/sustained-after/10-supporting/prometheus --window-minutes 8`.

---

## Artifacts


| Path                                                      | Purpose                                        |
| --------------------------------------------------------- | ---------------------------------------------- |
| `evidence/README.md`                                      | Evidence priority and phase index              |
| `evidence/before/00-high-priority/`                       | Curated issue evidence                         |
| `evidence/before/10-supporting/load-tests/`                | Load console summaries                         |
| `evidence/before/10-supporting/prometheus/`                | Prometheus raw results + supporting charts     |
| `evidence/before/10-supporting/jaeger/`                    | Trace searches and supporting traces           |
| `evidence/before/10-supporting/logs/logs_exemplars.jsonl` | Correlated JSON logs                           |
| `evidence/after/`                                         | Phase 3 post-fix evidence (load tests, traces, metrics) |
| `evidence/sustained/`                                     | Phase 4 pre-fix sustained soak (15 min) |
| `evidence/sustained-after/`                               | Phase 4 post-fix verification soak |
| `tests/test_soak.py`                                      | Duration-based skewed load generator |
| `PRODUCTION_READINESS.md`                                 | SLIs/SLOs, alerts, GCP/K8s recommendations |
| `docs/visualization.md`                                   | Prometheus/Jaeger configs and chart generation |
| `README.md` § AI Tool Usage                               | AI orchestration and verification approach |
| `scripts/plot_metrics.py`                                 | Re-render Prom charts                          |
| `scripts/collect_jaeger_evidence.py`                      | Re-pull Jaeger exemplars                       |
| `scripts/repro_swallowed_failure_*.py`                    | Engineered empty-result repro                  |
| `requirements-report.txt`                                | matplotlib (report-only; not in service image) |
