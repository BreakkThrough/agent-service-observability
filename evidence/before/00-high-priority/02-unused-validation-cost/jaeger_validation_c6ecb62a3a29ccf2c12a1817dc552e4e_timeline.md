# Trace c6ecb62a3a29ccf2c12a1817dc552e4e (validation)

| operation | start_ms | dur_ms | status | stage | in_tok | out_tok |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| POST /tasks | 0.0 | 10491.4 | OK |  |  |  |
| POST /tasks http receive | 0.08 | 4.83 | OK |  |  |  |
| queue_wait | 5.36 | 7423.39 | OK | queue_wait |  |  |
| run_task | 7428.8 | 3061.78 | OK |  |  |  |
| stage.plan | 7428.84 | 349.74 | OK | plan | 26 | 183 |
| llm_call | 7429.03 | 349.32 | OK | plan | 26 | 183 |
| POST | 7429.3 | 348.56 | OK |  |  |  |
| POST /v1/inference | 7430.34 | 346.9 | OK |  |  |  |
| POST /v1/inference http receive | 7430.62 | 0.03 | OK |  |  |  |
| mock_llm.inference | 7431.12 | 345.55 | OK |  |  |  |
| POST /v1/inference http send | 7776.92 | 0.24 | OK |  |  |  |
| POST /v1/inference http send | 7777.2 | 0.04 | OK |  |  |  |
| stage.tool_execution | 7778.63 | 693.35 | OK | tool_execution |  |  |
| tool.search | 7778.77 | 470.32 | OK |  |  |  |
| tool.database_lookup | 8249.19 | 198.03 | OK |  |  |  |
| tool.calculator | 8447.28 | 24.58 | OK |  |  |  |
| stage.summarize | 8472.05 | 641.57 | OK | summarize | 78 | 259 |
| llm_call | 8472.17 | 641.23 | OK | summarize | 78 | 259 |
| POST | 8472.44 | 640.56 | OK |  |  |  |
| POST /v1/inference | 8473.14 | 639.26 | OK |  |  |  |
| POST /v1/inference http receive | 8473.25 | 0.06 | OK |  |  |  |
| mock_llm.inference | 8473.48 | 638.47 | OK |  |  |  |
| POST /v1/inference http send | 9112.13 | 0.19 | OK |  |  |  |
| POST /v1/inference http send | 9112.36 | 0.03 | OK |  |  |  |
| stage.validation | 9113.67 | 1376.85 | OK | validation | 87 | 115 |
| llm_call | 9113.81 | 1376.36 | OK | validation | 87 | 115 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 1} | | | |
| POST | 9114.05 | 1.79 | ERROR |  |  |  |
| POST /v1/inference | 9114.6 | 0.96 | ERROR |  |  |  |
| POST /v1/inference http receive | 9114.69 | 0.06 | OK |  |  |  |
| mock_llm.inference | 9114.89 | 0.44 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 9115.4 | 0.11 | ERROR |  |  |  |
| POST /v1/inference http send | 9115.54 | 0.02 | OK |  |  |  |
| POST | 9638.61 | 850.8 | OK |  |  |  |
| POST /v1/inference | 9639.73 | 848.9 | OK |  |  |  |
| POST /v1/inference http receive | 9639.9 | 0.15 | OK |  |  |  |
| mock_llm.inference | 9640.3 | 847.61 | OK |  |  |  |
| POST /v1/inference http send | 10488.19 | 0.31 | OK |  |  |  |
| POST /v1/inference http send | 10488.57 | 0.05 | OK |  |  |  |
| POST /tasks http send | 10491.13 | 0.2 | OK |  |  |  |
| POST /tasks http send | 10491.37 | 0.03 | OK |  |  |  |
