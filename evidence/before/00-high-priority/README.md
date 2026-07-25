# High-priority before evidence

Review these folders in order:

1. [`01-tenant-queue-timeout/`](01-tenant-queue-timeout/) — 28.59s queue wait inside a 30s request timeout.
2. [`02-unused-validation-cost/`](02-unused-validation-cost/) — validation latency, calls, tokens, and cost.
3. [`03-swallowed-summary-failure/`](03-swallowed-summary-failure/) — labeled engineered reproduction of `COMPLETED` with an empty result.
4. [`04-retry-token-accounting/`](04-retry-token-accounting/) — retry events and inflated input-token accounting.

The complete raw exports remain under [`../10-supporting/`](../10-supporting/).
