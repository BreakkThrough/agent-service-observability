# Trace 3375615bf839e86cb9d43cbf09112f10 (timeout)

| operation | start_ms | dur_ms | status | stage | in_tok | out_tok |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| POST /tasks | 0.0 | 14494.47 | OK |  |  |  |
| POST /tasks http receive | 0.11 | 0.03 | OK |  |  |  |
| queue_wait | 0.5 | 11843.58 | OK | queue_wait |  |  |
| run_task | 11844.18 | 2649.53 | OK |  |  |  |
| stage.plan | 11844.24 | 558.69 | OK | plan | 22 | 90 |
| llm_call | 11844.58 | 558.2 | OK | plan | 22 | 90 |
| POST | 11845.08 | 557.38 | OK |  |  |  |
| POST /v1/inference | 11846.36 | 555.76 | OK |  |  |  |
| POST /v1/inference http receive | 11846.61 | 0.09 | OK |  |  |  |
| mock_llm.inference | 11846.99 | 554.72 | OK |  |  |  |
| POST /v1/inference http send | 12401.85 | 0.21 | OK |  |  |  |
| POST /v1/inference http send | 12402.09 | 0.02 | OK |  |  |  |
| stage.tool_execution | 12402.97 | 480.7 | OK | tool_execution |  |  |
| tool.search | 12403.09 | 398.68 | OK |  |  |  |
| tool.database_lookup | 12801.83 | 56.67 | OK |  |  |  |
| tool.calculator | 12858.59 | 24.88 | OK |  |  |  |
| stage.summarize | 12883.78 | 150.81 | OK | summarize | 74 | 182 |
| llm_call | 12883.96 | 150.44 | OK | summarize | 74 | 182 |
| POST | 12884.51 | 149.52 | OK |  |  |  |
| POST /v1/inference | 12885.87 | 147.74 | OK |  |  |  |
| POST /v1/inference http receive | 12886.11 | 0.08 | OK |  |  |  |
| mock_llm.inference | 12886.5 | 146.7 | OK |  |  |  |
| POST /v1/inference http send | 13033.35 | 0.2 | OK |  |  |  |
| POST /v1/inference http send | 13033.58 | 0.02 | OK |  |  |  |
| stage.validation | 13034.63 | 1459.02 | OK | validation | 87 | 59 |
| llm_call | 13034.78 | 1458.38 | OK | validation | 87 | 59 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 1} | | | |
| POST | 13035.0 | 1.84 | ERROR |  |  |  |
| POST /v1/inference | 13035.56 | 1.02 | ERROR |  |  |  |
| POST /v1/inference http receive | 13035.68 | 0.04 | OK |  |  |  |
| mock_llm.inference | 13035.88 | 0.47 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 13036.41 | 0.12 | ERROR |  |  |  |
| POST /v1/inference http send | 13036.56 | 0.02 | OK |  |  |  |
| POST | 13556.89 | 935.68 | OK |  |  |  |
| POST /v1/inference | 13557.86 | 933.94 | OK |  |  |  |
| POST /v1/inference http receive | 13557.97 | 0.04 | OK |  |  |  |
| mock_llm.inference | 13558.15 | 933.14 | OK |  |  |  |
| POST /v1/inference http send | 14491.5 | 0.23 | OK |  |  |  |
| POST /v1/inference http send | 14491.76 | 0.03 | OK |  |  |  |
| POST /tasks http send | 14494.18 | 0.2 | OK |  |  |  |
| POST /tasks http send | 14494.43 | 0.03 | OK |  |  |  |
