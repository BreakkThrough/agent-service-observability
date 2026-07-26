# Trace d5e98821649ad4ea15e1ab7c5b6f9168 (timeout)

| operation | start_ms | dur_ms | status | stage | in_tok | out_tok |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| POST /tasks | 0.0 | 3332.39 | OK |  |  |  |
| POST /tasks http receive | 0.14 | 41.1 | OK |  |  |  |
| queue_wait | 41.81 | 1088.97 | OK | queue_wait |  |  |
| run_task | 1130.82 | 2200.62 | OK |  |  |  |
| stage.plan | 1130.86 | 1556.37 | OK | plan | 22 | 61 |
| llm_call | 1130.99 | 1555.94 | OK | plan | 22 | 61 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 1} | | | |
| POST | 1131.19 | 3.58 | ERROR |  |  |  |
| POST /v1/inference | 1133.07 | 1.0 | ERROR |  |  |  |
| POST /v1/inference http receive | 1133.13 | 0.01 | OK |  |  |  |
| mock_llm.inference | 1133.24 | 0.36 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 1133.66 | 0.35 | ERROR |  |  |  |
| POST /v1/inference http send | 1134.04 | 0.02 | OK |  |  |  |
| POST | 1708.28 | 978.13 | OK |  |  |  |
| POST /v1/inference | 1709.39 | 976.43 | OK |  |  |  |
| POST /v1/inference http receive | 1709.51 | 0.07 | OK |  |  |  |
| mock_llm.inference | 1709.75 | 975.61 | OK |  |  |  |
| POST /v1/inference http send | 2685.55 | 0.21 | OK |  |  |  |
| POST /v1/inference http send | 2685.79 | 0.03 | OK |  |  |  |
| stage.tool_execution | 2687.29 | 453.0 | OK | tool_execution |  |  |
| tool.search | 2687.55 | 363.67 | OK |  |  |  |
| tool.database_lookup | 3051.29 | 76.31 | OK |  |  |  |
| tool.calculator | 3127.67 | 12.51 | OK |  |  |  |
| stage.summarize | 3140.35 | 190.98 | OK | summarize | 74 | 119 |
| llm_call | 3140.48 | 190.49 | OK | summarize | 74 | 119 |
| POST | 3140.76 | 189.26 | OK |  |  |  |
| POST /v1/inference | 3141.67 | 187.43 | OK |  |  |  |
| POST /v1/inference http receive | 3141.8 | 0.08 | OK |  |  |  |
| mock_llm.inference | 3142.06 | 185.87 | OK |  |  |  |
| POST /v1/inference http send | 3328.4 | 0.51 | OK |  |  |  |
| POST /v1/inference http send | 3329.01 | 0.07 | OK |  |  |  |
| POST /tasks http send | 3332.03 | 0.25 | OK |  |  |  |
| POST /tasks http send | 3332.33 | 0.05 | OK |  |  |  |
| stage.validation | 3368.38 | 820.37 | OK | validation | 58 | 120 |
| llm_call | 3368.7 | 819.79 | OK | validation | 58 | 120 |
| POST | 3369.23 | 818.7 | OK |  |  |  |
| POST /v1/inference | 3370.61 | 816.71 | OK |  |  |  |
| POST /v1/inference http receive | 3370.86 | 0.17 | OK |  |  |  |
| mock_llm.inference | 3371.41 | 815.43 | OK |  |  |  |
| POST /v1/inference http send | 4187.03 | 0.22 | OK |  |  |  |
| POST /v1/inference http send | 4187.28 | 0.03 | OK |  |  |  |
