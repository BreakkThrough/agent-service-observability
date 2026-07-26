# Trace 6b93708da951ce46c45b6a5c787f5045 (token_inflation)

| operation | start_ms | dur_ms | status | stage | in_tok | out_tok |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| POST /tasks | 0.0 | 10480.2 | OK |  |  |  |
| POST /tasks http receive | 0.38 | 0.03 | OK |  |  |  |
| queue_wait | 1.07 | 0.1 | OK | queue_wait |  |  |
| run_task | 1.21 | 10478.47 | OK |  |  |  |
| stage.plan | 1.26 | 7635.95 | OK | plan | 26 | 98 |
| llm_call | 1.47 | 7635.5 | OK | plan | 26 | 98 |
| POST | 1.87 | 7634.62 | OK |  |  |  |
| POST /v1/inference | 3.13 | 7632.67 | OK |  |  |  |
| POST /v1/inference http receive | 3.24 | 0.07 | OK |  |  |  |
| mock_llm.inference | 3.52 | 7631.67 | OK |  |  |  |
| POST /v1/inference http send | 7635.43 | 0.28 | OK |  |  |  |
| POST /v1/inference http send | 7635.76 | 0.04 | OK |  |  |  |
| stage.tool_execution | 7637.27 | 547.65 | OK | tool_execution |  |  |
| tool.search | 7637.43 | 452.41 | OK |  |  |  |
| tool.database_lookup | 8089.94 | 83.83 | OK |  |  |  |
| tool.calculator | 8173.81 | 10.98 | OK |  |  |  |
| stage.summarize | 8184.98 | 2294.64 | OK | summarize | 78 | 226 |
| llm_call | 8185.16 | 2294.25 | OK | summarize | 78 | 226 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 1} | | | |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 2} | | | |
| POST | 8185.47 | 2.02 | ERROR |  |  |  |
| POST /v1/inference | 8186.19 | 0.99 | ERROR |  |  |  |
| POST /v1/inference http receive | 8186.31 | 0.04 | OK |  |  |  |
| mock_llm.inference | 8186.51 | 0.43 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 8187.01 | 0.13 | ERROR |  |  |  |
| POST /v1/inference http send | 8187.16 | 0.02 | OK |  |  |  |
| POST | 8701.48 | 2.42 | ERROR |  |  |  |
| POST /v1/inference | 8702.3 | 1.28 | ERROR |  |  |  |
| POST /v1/inference http receive | 8702.43 | 0.08 | OK |  |  |  |
| mock_llm.inference | 8702.69 | 0.61 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 8703.38 | 0.14 | ERROR |  |  |  |
| POST /v1/inference http send | 8703.55 | 0.02 | OK |  |  |  |
| POST | 9803.48 | 675.53 | OK |  |  |  |
| POST /v1/inference | 9804.57 | 673.88 | OK |  |  |  |
| POST /v1/inference http receive | 9804.68 | 0.07 | OK |  |  |  |
| mock_llm.inference | 9804.95 | 672.89 | OK |  |  |  |
| POST /v1/inference http send | 10478.08 | 0.27 | OK |  |  |  |
| POST /v1/inference http send | 10478.4 | 0.04 | OK |  |  |  |
| POST /tasks http send | 10479.98 | 0.16 | OK |  |  |  |
| POST /tasks http send | 10480.17 | 0.02 | OK |  |  |  |
| stage.validation | 10480.39 | 847.78 | OK | validation | 60 | 65 |
| llm_call | 10480.54 | 847.2 | OK | validation | 60 | 65 |
| POST | 10480.77 | 845.56 | OK |  |  |  |
| POST /v1/inference | 10481.36 | 843.95 | OK |  |  |  |
| POST /v1/inference http receive | 10481.48 | 0.07 | OK |  |  |  |
| mock_llm.inference | 10481.72 | 842.79 | OK |  |  |  |
| POST /v1/inference http send | 11324.81 | 0.36 | OK |  |  |  |
| POST /v1/inference http send | 11325.25 | 0.05 | OK |  |  |  |
