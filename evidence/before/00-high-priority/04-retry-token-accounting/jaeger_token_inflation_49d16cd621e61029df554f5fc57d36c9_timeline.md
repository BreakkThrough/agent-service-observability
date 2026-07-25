# Trace 49d16cd621e61029df554f5fc57d36c9 (token_inflation)

| operation | start_ms | dur_ms | status | stage | in_tok | out_tok |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| POST /tasks | 0.0 | 8733.65 | OK |  |  |  |
| POST /tasks http receive | 0.07 | 43.4 | OK |  |  |  |
| queue_wait | 44.03 | 4566.05 | OK | queue_wait |  |  |
| run_task | 4610.12 | 4123.06 | OK |  |  |  |
| stage.plan | 4610.14 | 333.81 | OK | plan | 26 | 67 |
| llm_call | 4610.27 | 333.39 | OK | plan | 26 | 67 |
| POST | 4610.5 | 332.58 | OK |  |  |  |
| POST /v1/inference | 4611.24 | 331.19 | OK |  |  |  |
| POST /v1/inference http receive | 4611.34 | 0.01 | OK |  |  |  |
| mock_llm.inference | 4611.48 | 330.29 | OK |  |  |  |
| POST /v1/inference http send | 4942.07 | 0.27 | OK |  |  |  |
| POST /v1/inference http send | 4942.39 | 0.04 | OK |  |  |  |
| stage.tool_execution | 4944.02 | 524.4 | OK | tool_execution |  |  |
| tool.search | 4944.21 | 341.27 | OK |  |  |  |
| tool.database_lookup | 5285.54 | 158.08 | OK |  |  |  |
| tool.calculator | 5443.7 | 24.58 | OK |  |  |  |
| stage.summarize | 5468.49 | 665.92 | OK | summarize | 78 | 268 |
| llm_call | 5468.88 | 665.33 | OK | summarize | 78 | 268 |
| POST | 5469.35 | 664.45 | OK |  |  |  |
| POST /v1/inference | 5470.31 | 662.99 | OK |  |  |  |
| POST /v1/inference http receive | 5470.43 | 0.06 | OK |  |  |  |
| mock_llm.inference | 5470.65 | 662.13 | OK |  |  |  |
| POST /v1/inference http send | 6133.01 | 0.22 | OK |  |  |  |
| POST /v1/inference http send | 6133.27 | 0.03 | OK |  |  |  |
| stage.validation | 6134.46 | 2598.68 | OK | validation | 120 | 57 |
| llm_call | 6134.59 | 2598.36 | OK | validation | 120 | 57 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 1} | | | |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 2} | | | |
| POST | 6134.82 | 2.4 | ERROR |  |  |  |
| POST /v1/inference | 6135.67 | 1.1 | ERROR |  |  |  |
| POST /v1/inference http receive | 6135.84 | 0.02 | OK |  |  |  |
| mock_llm.inference | 6136.05 | 0.49 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 6136.61 | 0.12 | ERROR |  |  |  |
| POST /v1/inference http send | 6136.75 | 0.02 | OK |  |  |  |
| POST | 6654.49 | 2.31 | ERROR |  |  |  |
| POST /v1/inference | 6655.25 | 1.2 | ERROR |  |  |  |
| POST /v1/inference http receive | 6655.37 | 0.08 | OK |  |  |  |
| mock_llm.inference | 6655.76 | 0.43 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 6656.26 | 0.15 | ERROR |  |  |  |
| POST /v1/inference http send | 6656.43 | 0.02 | OK |  |  |  |
| POST | 7794.42 | 938.16 | OK |  |  |  |
| POST /v1/inference | 7795.46 | 936.69 | OK |  |  |  |
| POST /v1/inference http receive | 7795.65 | 0.1 | OK |  |  |  |
| mock_llm.inference | 7795.99 | 935.72 | OK |  |  |  |
| POST /v1/inference http send | 8731.91 | 0.18 | OK |  |  |  |
| POST /v1/inference http send | 8732.12 | 0.02 | OK |  |  |  |
| POST /tasks http send | 8733.48 | 0.12 | OK |  |  |  |
| POST /tasks http send | 8733.63 | 0.02 | OK |  |  |  |
