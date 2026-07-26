# Trace 132f9bd91097684cda68981a34a88a63 (token_inflation)

| operation | start_ms | dur_ms | status | stage | in_tok | out_tok |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| POST /tasks | 0.0 | 3149.38 | OK |  |  |  |
| POST /tasks http receive | 0.14 | 0.01 | OK |  |  |  |
| queue_wait | 0.6 | 0.08 | OK | queue_wait |  |  |
| run_task | 0.7 | 3148.19 | OK |  |  |  |
| stage.plan | 0.73 | 732.67 | OK | plan | 26 | 54 |
| llm_call | 0.89 | 732.3 | OK | plan | 26 | 54 |
| POST | 1.18 | 731.58 | OK |  |  |  |
| POST /v1/inference | 1.92 | 730.16 | OK |  |  |  |
| POST /v1/inference http receive | 2.04 | 0.04 | OK |  |  |  |
| mock_llm.inference | 2.23 | 729.39 | OK |  |  |  |
| POST /v1/inference http send | 731.81 | 0.2 | OK |  |  |  |
| POST /v1/inference http send | 732.04 | 0.03 | OK |  |  |  |
| stage.tool_execution | 733.46 | 365.64 | OK | tool_execution |  |  |
| tool.search | 733.62 | 365.08 | OK |  |  |  |
| tool.database_lookup | 733.66 | 131.2 | OK |  |  |  |
| tool.calculator | 733.68 | 36.4 | OK |  |  |  |
| stage.summarize | 1099.22 | 2049.62 | OK | summarize | 78 | 271 |
| llm_call | 1099.62 | 2049.0 | OK | summarize | 78 | 271 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 1} | | | |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 2} | | | |
| POST | 1100.16 | 4.87 | ERROR |  |  |  |
| POST /v1/inference | 1101.68 | 2.33 | ERROR |  |  |  |
| POST /v1/inference http receive | 1101.93 | 0.14 | OK |  |  |  |
| mock_llm.inference | 1102.39 | 0.91 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 1103.46 | 0.41 | ERROR |  |  |  |
| POST /v1/inference http send | 1103.94 | 0.05 | OK |  |  |  |
| POST | 1734.76 | 2.33 | ERROR |  |  |  |
| POST /v1/inference | 1735.54 | 1.07 | ERROR |  |  |  |
| POST /v1/inference http receive | 1735.67 | 0.04 | OK |  |  |  |
| mock_llm.inference | 1735.87 | 0.44 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 1736.4 | 0.15 | ERROR |  |  |  |
| POST /v1/inference http send | 1736.59 | 0.02 | OK |  |  |  |
| POST | 2830.89 | 317.32 | OK |  |  |  |
| POST /v1/inference | 2832.05 | 315.69 | OK |  |  |  |
| POST /v1/inference http receive | 2832.27 | 0.02 | OK |  |  |  |
| mock_llm.inference | 2832.55 | 314.67 | OK |  |  |  |
| POST /v1/inference http send | 3147.42 | 0.24 | OK |  |  |  |
| POST /v1/inference http send | 3147.7 | 0.03 | OK |  |  |  |
| POST /tasks http send | 3149.2 | 0.13 | OK |  |  |  |
| POST /tasks http send | 3149.36 | 0.02 | OK |  |  |  |
| stage.validation | 3149.57 | 223.39 | OK | validation | 58 | 105 |
| llm_call | 3149.73 | 222.88 | OK | validation | 58 | 105 |
| POST | 3149.97 | 222.04 | OK |  |  |  |
| POST /v1/inference | 3150.61 | 220.77 | OK |  |  |  |
| POST /v1/inference http receive | 3150.72 | 0.06 | OK |  |  |  |
| mock_llm.inference | 3150.97 | 220.0 | OK |  |  |  |
| POST /v1/inference http send | 3371.14 | 0.18 | OK |  |  |  |
| POST /v1/inference http send | 3371.36 | 0.02 | OK |  |  |  |
