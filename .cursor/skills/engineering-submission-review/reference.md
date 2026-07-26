# Engineering Submission Review — Reference Checklists

## Observability — Tracing

- [ ] Parent-child spans
- [ ] Context propagation (HTTP/gRPC across services)
- [ ] Retry spans or events
- [ ] Tool execution spans
- [ ] LLM spans with semantic attributes
- [ ] Error spans and status codes
- [ ] Span attributes (task, tenant, stage)
- [ ] Tenant information
- [ ] Priority information

## Observability — Metrics

- [ ] Request rate
- [ ] Error rate
- [ ] Latency histogram
- [ ] Retry count
- [ ] Queue depth / in-flight counters
- [ ] LLM latency
- [ ] Tool latency
- [ ] Resource usage (CPU, memory, RSS)
- [ ] Success rate (explicit or derivable)
- [ ] Tenant labels (where appropriate)
- [ ] Priority labels (where appropriate)
- [ ] Cardinality discipline (no task_id/prompt on metric labels)

## Observability — Logs

- [ ] Structured JSON
- [ ] Trace ID
- [ ] Span ID
- [ ] Log levels used appropriately
- [ ] Useful messages and event names
- [ ] Error context
- [ ] Correlation with traces and metrics

## Observability — Dashboards

- Useful and actionable?
- Too noisy?
- Missing critical metrics?
- Live dashboard vs static charts?

## Diagnosis — Per-issue rubric

For each reported issue evaluate:

| Dimension | Questions |
| --------- | ----------- |
| Severity | Critical / High / Medium / Low — justified? |
| Evidence quality | Metrics, traces, logs, load tests — sufficient? |
| Proof | Can evidence actually prove the issue? |
| Telemetry consistency | Believable and cross-correlated? |
| Root cause | Correct, incomplete, or wrong? |
| Discovery | Logical and reproducible? |
| Proposed fix | Correct? Alternatives? Regression risk? |
| Impact | Expected production effect if shipped? |

## Code quality

- Architecture and organization
- SOLID, readability, maintainability
- Error handling and retry logic
- Configuration and dependency injection
- Logging practices
- Testing depth (unit vs integration vs observability)
- Performance, thread safety, concurrency
- Resource cleanup and graceful shutdown
- Naming and documentation

## Production readiness

- Configuration and secrets handling
- Health vs readiness probes
- Graceful shutdown
- Monitoring and alerting (documented vs wired)
- Scaling and multi-replica concerns
- Docker: non-root, limits, HEALTHCHECK
- Retry policies, timeouts, circuit breakers
- API rate limiting and failure handling

## Security

- Sensitive logging
- Secrets in code or compose files
- Hardcoded credentials
- Input validation at trust boundaries
- Injection and unsafe deserialization
- Authentication and authorization
- PII exposure in spans/logs/errors

## Performance

- Slow paths and blocking operations
- Repeated work and memory growth
- Concurrency bottlenecks and lock contention
- Excessive retries
- Connection reuse and pooling
- Observability overhead (metrics, traces, logs)

## Documentation

- README completeness and reproducibility
- Diagnosis report auditability
- Architecture explanation
- Dashboard/visualization docs
- Run instructions
- AI tool usage honesty (claims vs verification)

## Hire bar signals

**Strong hire indicators**

- Evidence maps 1:1 to report claims
- Root cause traced to specific code paths
- Before/after measured on same workload
- Honest about engineered repros and limitations
- Production-minded observability (cardinality, privacy, Collector boundary)

**No-hire indicators**

- Claims without artifacts
- Metrics that contradict traces
- "Fixed" issues with no code change
- Observability that only works in demo paths
- Missing assignment deliverables with no acknowledgment
