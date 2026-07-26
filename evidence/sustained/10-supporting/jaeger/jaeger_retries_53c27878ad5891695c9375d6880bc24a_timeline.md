# Trace 53c27878ad5891695c9375d6880bc24a (retries)

| operation | start_ms | dur_ms | status | stage | in_tok | out_tok |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| POST /tasks | 0.0 | 3892.88 | OK |  |  |  |
| POST /tasks http receive | 1.04 | 41.87 | OK |  |  |  |
| queue_wait | 43.47 | 0.08 | OK | queue_wait |  |  |
| run_task | 43.59 | 3848.32 | OK |  |  |  |
| stage.plan | 43.62 | 2665.06 | OK | plan | 26 | 71 |
| llm_call | 43.77 | 2664.69 | OK | plan | 26 | 71 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 429", "http.status_code": 429, "retry.attempt": 1} | | | |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 2} | | | |
| POST | 44.06 | 2.66 | ERROR |  |  |  |
| POST /v1/inference | 45.13 | 1.16 | OK |  |  |  |
| POST /v1/inference http receive | 45.38 | 0.08 | OK |  |  |  |
| mock_llm.inference | 45.61 | 0.44 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "429: Rate limit exceeded", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 70, in inference\n    raise HTTPException(status_code=429, detail=\"Rate limit exceeded\")\nfastapi.exceptions.HTTPException: 429: Rate limit exceeded\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 46.12 | 0.13 | OK |  |  |  |
| POST /v1/inference http send | 46.27 | 0.02 | OK |  |  |  |
| POST | 665.58 | 2.65 | ERROR |  |  |  |
| POST /v1/inference | 666.76 | 1.08 | ERROR |  |  |  |
| POST /v1/inference http receive | 666.88 | 0.07 | OK |  |  |  |
| mock_llm.inference | 667.12 | 0.46 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 667.65 | 0.14 | ERROR |  |  |  |
| POST /v1/inference http send | 667.81 | 0.02 | OK |  |  |  |
| POST | 1909.46 | 798.61 | OK |  |  |  |
| POST /v1/inference | 1910.63 | 796.98 | OK |  |  |  |
| POST /v1/inference http receive | 1910.84 | 0.1 | OK |  |  |  |
| mock_llm.inference | 1911.17 | 796.05 | OK |  |  |  |
| POST /v1/inference http send | 2707.37 | 0.18 | OK |  |  |  |
| POST /v1/inference http send | 2707.58 | 0.03 | OK |  |  |  |
| stage.tool_execution | 2708.72 | 328.96 | OK | tool_execution |  |  |
| tool.search | 2708.85 | 191.83 | OK |  |  |  |
| tool.database_lookup | 2900.75 | 104.22 | OK |  |  |  |
| tool.calculator | 3005.03 | 32.54 | OK |  |  |  |
| stage.summarize | 3037.76 | 854.06 | OK | summarize | 78 | 123 |
| llm_call | 3037.89 | 853.58 | OK | summarize | 78 | 123 |
| POST | 3038.19 | 852.53 | OK |  |  |  |
| POST /v1/inference | 3039.18 | 850.73 | OK |  |  |  |
| POST /v1/inference http receive | 3039.39 | 0.19 | OK |  |  |  |
| mock_llm.inference | 3040.15 | 849.04 | OK |  |  |  |
| POST /v1/inference http send | 3889.47 | 0.31 | OK |  |  |  |
| POST /v1/inference http send | 3889.85 | 0.05 | OK |  |  |  |
| POST /tasks http send | 3892.49 | 0.26 | OK |  |  |  |
| POST /tasks http send | 3892.82 | 0.05 | OK |  |  |  |
| stage.validation | 3893.31 | 982.59 | OK | validation | 60 | 117 |
| llm_call | 3893.68 | 981.99 | OK | validation | 60 | 117 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 429", "http.status_code": 429, "retry.attempt": 1} | | | |
| POST | 3894.06 | 4.55 | ERROR |  |  |  |
| POST /v1/inference | 3896.03 | 1.56 | OK |  |  |  |
| POST /v1/inference http receive | 3896.18 | 0.15 | OK |  |  |  |
| mock_llm.inference | 3896.55 | 0.67 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "429: Rate limit exceeded", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 70, in inference\n    raise HTTPException(status_code=429, detail=\"Rate limit exceeded\")\nfastapi.exceptions.HTTPException: 429: Rate limit exceeded\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 3897.33 | 0.2 | OK |  |  |  |
| POST /v1/inference http send | 3897.56 | 0.03 | OK |  |  |  |
| POST | 4520.89 | 354.36 | OK |  |  |  |
| POST /v1/inference | 4522.32 | 352.41 | OK |  |  |  |
| POST /v1/inference http receive | 4522.41 | 0.01 | OK |  |  |  |
| mock_llm.inference | 4522.59 | 351.52 | OK |  |  |  |
| POST /v1/inference http send | 4874.34 | 0.31 | OK |  |  |  |
| POST /v1/inference http send | 4874.7 | 0.04 | OK |  |  |  |
