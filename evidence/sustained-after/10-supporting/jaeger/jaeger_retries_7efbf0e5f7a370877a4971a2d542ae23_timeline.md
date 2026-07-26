# Trace 7efbf0e5f7a370877a4971a2d542ae23 (retries)

| operation | start_ms | dur_ms | status | stage | in_tok | out_tok |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| POST /tasks | 0.0 | 1219.23 | OK |  |  |  |
| POST /tasks http receive | 0.23 | 40.77 | OK |  |  |  |
| queue_wait | 41.87 | 0.13 | OK | queue_wait |  |  |
| run_task | 42.07 | 1176.66 | OK |  |  |  |
| stage.plan | 42.14 | 615.9 | OK | plan | 26 | 65 |
| llm_call | 42.43 | 615.39 | OK | plan | 26 | 65 |
| POST | 42.82 | 614.62 | OK |  |  |  |
| POST /v1/inference | 43.82 | 613.12 | OK |  |  |  |
| POST /v1/inference http receive | 44.04 | 0.12 | OK |  |  |  |
| mock_llm.inference | 44.55 | 611.93 | OK |  |  |  |
| POST /v1/inference http send | 656.67 | 0.2 | OK |  |  |  |
| POST /v1/inference http send | 656.91 | 0.03 | OK |  |  |  |
| stage.tool_execution | 658.09 | 360.88 | OK | tool_execution |  |  |
| tool.search | 658.27 | 360.55 | OK |  |  |  |
| tool.database_lookup | 658.31 | 189.54 | OK |  |  |  |
| tool.calculator | 658.33 | 26.54 | OK |  |  |  |
| stage.summarize | 1019.04 | 199.64 | OK | summarize | 78 | 159 |
| llm_call | 1019.18 | 199.29 | OK | summarize | 78 | 159 |
| POST | 1019.46 | 198.62 | OK |  |  |  |
| POST /v1/inference | 1020.38 | 197.23 | OK |  |  |  |
| POST /v1/inference http receive | 1020.7 | 0.13 | OK |  |  |  |
| mock_llm.inference | 1021.13 | 196.01 | OK |  |  |  |
| POST /v1/inference http send | 1217.35 | 0.19 | OK |  |  |  |
| POST /v1/inference http send | 1217.57 | 0.03 | OK |  |  |  |
| POST /tasks http send | 1219.04 | 0.13 | OK |  |  |  |
| POST /tasks http send | 1219.2 | 0.02 | OK |  |  |  |
| stage.validation | 1219.43 | 4512.06 | OK | validation | 58 | 115 |
| llm_call | 1219.59 | 4511.7 | OK | validation | 58 | 115 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 1} | | | |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 2} | | | |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 3} | | | |
| POST | 1219.82 | 3.02 | ERROR |  |  |  |
| POST /v1/inference | 1221.36 | 1.17 | ERROR |  |  |  |
| POST /v1/inference http receive | 1221.47 | 0.06 | OK |  |  |  |
| mock_llm.inference | 1221.69 | 0.51 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 1222.29 | 0.18 | ERROR |  |  |  |
| POST /v1/inference http send | 1222.5 | 0.02 | OK |  |  |  |
| POST | 1801.4 | 2.92 | ERROR |  |  |  |
| POST /v1/inference | 1802.95 | 1.05 | ERROR |  |  |  |
| POST /v1/inference http receive | 1803.06 | 0.04 | OK |  |  |  |
| mock_llm.inference | 1803.28 | 0.41 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 1803.78 | 0.16 | ERROR |  |  |  |
| POST /v1/inference http send | 1803.97 | 0.02 | OK |  |  |  |
| POST | 2985.45 | 3.06 | ERROR |  |  |  |
| POST /v1/inference | 2986.4 | 1.51 | ERROR |  |  |  |
| POST /v1/inference http receive | 2986.61 | 0.1 | OK |  |  |  |
| mock_llm.inference | 2986.93 | 0.63 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 2987.71 | 0.15 | ERROR |  |  |  |
| POST /v1/inference http send | 2987.89 | 0.02 | OK |  |  |  |
| POST | 5050.47 | 680.37 | OK |  |  |  |
| POST /v1/inference | 5051.45 | 678.89 | OK |  |  |  |
| POST /v1/inference http receive | 5051.64 | 0.11 | OK |  |  |  |
| mock_llm.inference | 5051.99 | 677.89 | OK |  |  |  |
| POST /v1/inference http send | 5730.07 | 0.2 | OK |  |  |  |
| POST /v1/inference http send | 5730.31 | 0.03 | OK |  |  |  |
