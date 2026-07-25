# Diagnosis Report — Agent Platform Issues

**Scope:** Phase 2 diagnosis only (no production fixes). All numbers, trace IDs, timestamps, and log lines below come from the live Compose stack during this investigation.

**Evidence root:** [`evidence/`](evidence/)
**Load generator:** `python -m tests.test_load` (3 rounds × 100 requests, concurrency 15)
**Captured at:** 2026-07-25 (UTC logs ~10:35–10:42)

Evidence is phase-separated:

- `evidence/before/00-high-priority/` — curated evidence for the four confirmed issues.
- `evidence/before/10-supporting/` — complete load, Prometheus, Jaeger, and log exports.
- `evidence/after/` — reserved for Phase 3 post-fix evidence; currently contains no measurements.

---

## Load test summary (raw)


| Round | Completed | Failed | Empty result | P50    | P95    | P99    | Max    |
| ----- | --------- | ------ | ------------ | ------ | ------ | ------ | ------ |
| 1     | 84        | 16     | 0            | 14.33s | 30.01s | 30.06s | 30.06s |
| 2     | 91        | 9      | 0            | 12.30s | 30.01s | 30.05s | 30.05s |
| 3     | 99        | 1      | 0            | 11.65s | 26.10s | 30.01s | 30.01s |


Full console dumps: `evidence/before/10-supporting/load-tests/load_round{1,2,3}.txt`.

Prometheus snapshot after those rounds (`evidence/before/10-supporting/prometheus/raw/prom_instant_bundle.json` / `evidence/before/00-high-priority/02-unused-validation-cost/cost_quantification.json`):


| Metric                                        | Value               |
| --------------------------------------------- | ------------------- |
| `task_requests_total` completed / failed      | 274 / 26            |
| P50 queue wait / duration (5m)                | 13.25s / 13.11s     |
| P95 queue wait / duration (5m)                | **39.84s / 41.13s** |
| Cache hit ratio                               | 16.3%               |
| LLM calls (200) plan / summarize / validation | 245 / 234 / 225     |
| LLM retries 500 / 429 (all stages)            | 79 / 40             |
| Token totals input / output                   | 37,158 / 119,223    |
| Estimated $ (`$0.003`/`$0.015` per 1k)        | **$1.90**           |


Charts: `evidence/before/00-high-priority/01-tenant-queue-timeout/p95_queue_vs_duration.png`, `evidence/before/10-supporting/prometheus/charts/tenant_lock_queue_depth.png`, `evidence/before/00-high-priority/04-retry-token-accounting/llm_retries_by_status.png`, etc. Regenerable via `python scripts/plot_metrics.py`.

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

In `src/main.py`:

1. `_guarded_execute` holds a **per-tenant** `asyncio.Lock` **for the entire pipeline**, not a short critical section (`lock.acquire()` before work, `lock.release()` only in `finally` after `run_task` returns).
2. `create_task` wraps that whole wait+execute path in `asyncio.wait_for(..., timeout=TASK_TIMEOUT_SECONDS)` (default **30s**).

So under multi-tenant concurrent load (3 tenants, concurrency 15, `MAX_CONCURRENT_TASKS=5`), same-tenant tasks queue behind the lock. Waiting burns the timeout budget; many requests never get a fair execution window.

### Discovery path

1. Load summary showed P95/P99 glued to 30s and a large failed count.
2. Prometheus: P95 queue wait ≈ P95 duration → latency is queueing, not LLM.
3. Jaeger error search (`error=true`) → traces with `otel.status_description=timeout` and `queue_wait` ≈ 28–29s.
4. Logs for task `4242bb7f-…` confirmed ~28s gap before plan started, then `task.failed` at 30.0003s.



### Proposed fix

- Hold the tenant lock only around tenant-state mutations (or drop it if there is no shared mutable tenant state — the comment claims race prevention but tools/LLM are stateless per task).
- Start `TASK_TIMEOUT_SECONDS` **after** lock+semaphore acquisition (timeout the pipeline, not the wait), or use separate wait/deadline budgets.
- Prefer fairness: per-tenant queue with bounded wait + explicit `429/503` when the wait budget is exceeded, instead of silent 30s failures.



### Before / After

> Fix not yet implemented — see Phase 3.
> **Before (this phase):** P95 queue wait ≈ 39.8s, P95 duration ≈ 41.1s, 26 failed / 274 completed in the Prometheus snapshot; timeout exemplar spent 28.59s of 30s in `queue_wait`.
> **After:** *(fill with post-fix PromQL + exemplar traces)*

---



## Issue 2 — “Quality validation” LLM stage never gates the response



### Evidence

**Call volume.** Successful LLM calls by stage (Prometheus):


| stage      | `llm_calls_total{status_code="200"}` |
| ---------- | ------------------------------------ |
| plan       | 245                                  |
| summarize  | 234                                  |
| validation | **225**                              |


Validation is ~32% of successful LLM invocations — roughly one full stage per completed task.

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



### Proposed fix

Pick one:

- **Delete** the validation call (fastest cost/latency win), or
- **Use** it: fail/retry when score < threshold or compliance flags fire, and record the decision on the span + response metadata.

Until it gates something, it is pure spend.

### Before / After

> Fix not yet implemented — see Phase 3.
> **Before:** 225 validation LLM successes; ~~17.7% of stage $ (~~$0.34 of $1.90).
> **After:** *(validation calls → 0, or gated failure rate + $ delta)*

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



### Proposed fix

Treat any summarize `error` (or empty `text` after error) as failure:

```python
if summary.get("error") or not (summary.get("text") or "").strip():
    return _failed(...)
```

Do not run validation after a failed summarize. Add a regression test for exhausted summarize retries.

### Before / After

> Fix not yet implemented — see Phase 3.
> **Before (repro):** status=`completed`, result=`""`, `task_result_empty_total=1`, summarize span ERROR.
> **After:** *(expect status=*`failed`*, empty counter unchanged on this path, no validation span)*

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

### Root cause

`src/llm_client.py` lines that accumulate word counts on 500 and fold them into the success payload’s `prompt_tokens`. Failed attempts did not produce billable completion text from the provider; stuffing their word counts into the success response conflates “retry tax” with real usage.

### Discovery path

1. Code review of `accumulated_tokens` on 500.
2. Jaeger search for `llm_call` spans with multiple `retry_attempt` + high `gen_ai.usage.input_tokens`.
3. Correlated validation log: `prompt_length=191` vs reported `prompt_tokens=120` after two 500s — consistent with the accumulation formula.



### Proposed fix

- Report provider tokens from the **successful** response only.
- Optionally track `retry_prompt_tokens_estimate` as a separate span attribute / metric — do not add it into `prompt_tokens` used for billing rollups.



### Before / After

> Fix not yet implemented — see Phase 3.
> **Before:** validation span reported 120 input tokens after 2×500 (≈2× true success tokens).
> **After:** *(same exemplar path should report ~provider success tokens only)*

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

- **500:** short backoff, limited attempts — likely sticky instance failure; failing fast frees the tenant lock sooner (interacts with Issue 1).
- **429:** honor `Retry-After` when present; longer/smoother backoff; avoid stampeding the limiter (we already have a client token bucket, but upstream 429 means we still exceeded *their* budget).

**Position:** split policies. 429 is a explicit back-pressure signal; treating it like 500 burns lock-held time (Issue 1) and amplifies contention. Prefer: on 429, sleep `max(Retry-After, backoff)` capped; on 500, fewer attempts / faster fail.

**When this would flip:** if the upstream never returns 429 (or always returns bogus `Retry-After`), or if product requires “keep trying at all costs” for interactive urgent tasks — then a single aggressive retry loop may be acceptable, with the cost paid in queue wait and timeouts.

### Other trade-off noted (not a separate bug)

Per-tenant total ordering via a lock buys serializability at the cost of head-of-line blocking. If tenants do not share mutable server-side state across tasks, the lock’s benefit is near zero and its cost (Issue 1) dominates. Revisit with an explicit consistency requirement before keeping it.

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
| `evidence/after/`                                         | Phase 3 post-fix evidence placeholder          |
| `scripts/plot_metrics.py`                                 | Re-render Prom charts                          |
| `scripts/collect_jaeger_evidence.py`                      | Re-pull Jaeger exemplars                       |
| `scripts/repro_swallowed_failure_*.py`                    | Engineered empty-result repro                  |
| `requirements-report.txt`                                | matplotlib (report-only; not in service image) |
