# Trace 241e321cc323a8e645f948fd1b05b090 (tenant_quiet)

| operation | start_ms | dur_ms | status | stage | in_tok | out_tok |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| POST /tasks | 0.0 | 1705.04 | OK |  |  |  |
| POST /tasks http receive | 0.14 | 0.01 | OK |  |  |  |
| queue_wait | 0.6 | 0.09 | OK | queue_wait |  |  |
| run_task | 0.72 | 1703.82 | OK |  |  |  |
| stage.plan | 0.75 | 277.37 | OK | plan | 26 | 210 |
| llm_call | 0.89 | 276.85 | OK | plan | 26 | 210 |
| POST | 1.17 | 275.99 | OK |  |  |  |
| POST /v1/inference | 3.54 | 273.02 | OK |  |  |  |
| POST /v1/inference http receive | 3.75 | 0.06 | OK |  |  |  |
| mock_llm.inference | 4.03 | 272.08 | OK |  |  |  |
| POST /v1/inference http send | 276.32 | 0.19 | OK |  |  |  |
| POST /v1/inference http send | 276.53 | 0.03 | OK |  |  |  |
| stage.tool_execution | 278.21 | 219.14 | OK | tool_execution |  |  |
| tool.search | 278.63 | 218.56 | OK |  |  |  |
| tool.database_lookup | 278.68 | 113.72 | OK |  |  |  |
| tool.calculator | 278.71 | 28.48 | OK |  |  |  |
| stage.summarize | 497.4 | 1207.08 | OK | summarize | 78 | 282 |
| llm_call | 497.53 | 1206.74 | OK | summarize | 78 | 282 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 1} | | | |
| POST | 497.83 | 2.39 | ERROR |  |  |  |
| POST /v1/inference | 498.67 | 1.05 | ERROR |  |  |  |
| POST /v1/inference http receive | 498.78 | 0.04 | OK |  |  |  |
| mock_llm.inference | 498.98 | 0.45 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 499.51 | 0.15 | ERROR |  |  |  |
| POST /v1/inference http send | 499.69 | 0.02 | OK |  |  |  |
| POST | 1056.76 | 647.06 | OK |  |  |  |
| POST /v1/inference | 1057.63 | 645.67 | OK |  |  |  |
| POST /v1/inference http receive | 1057.75 | 0.06 | OK |  |  |  |
| mock_llm.inference | 1058.05 | 644.76 | OK |  |  |  |
| POST /v1/inference http send | 1703.03 | 0.2 | OK |  |  |  |
| POST /v1/inference http send | 1703.26 | 0.03 | OK |  |  |  |
| POST /tasks http send | 1704.85 | 0.13 | OK |  |  |  |
| POST /tasks http send | 1705.01 | 0.02 | OK |  |  |  |
| stage.validation | 1705.26 | 106.25 | OK | validation | 60 | 107 |
| llm_call | 1705.41 | 105.74 | OK | validation | 60 | 107 |
| POST | 1705.64 | 104.89 | OK |  |  |  |
| POST /v1/inference | 1706.33 | 103.55 | OK |  |  |  |
| POST /v1/inference http receive | 1706.44 | 0.06 | OK |  |  |  |
| mock_llm.inference | 1706.67 | 102.73 | OK |  |  |  |
| POST /v1/inference http send | 1809.59 | 0.21 | OK |  |  |  |
| POST /v1/inference http send | 1809.84 | 0.03 | OK |  |  |  |
