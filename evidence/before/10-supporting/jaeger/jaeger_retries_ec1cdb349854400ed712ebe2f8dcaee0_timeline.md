# Trace ec1cdb349854400ed712ebe2f8dcaee0 (retries)

| operation | start_ms | dur_ms | status | stage | in_tok | out_tok |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| POST /tasks | 0.0 | 22373.52 | OK |  |  |  |
| POST /tasks http receive | 0.15 | 0.01 | OK |  |  |  |
| queue_wait | 0.6 | 18494.97 | OK | queue_wait |  |  |
| run_task | 18495.61 | 3877.39 | OK |  |  |  |
| stage.plan | 18495.64 | 1242.22 | OK | plan | 20 | 254 |
| llm_call | 18495.78 | 1241.81 | OK | plan | 20 | 254 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 429", "http.status_code": 429, "retry.attempt": 1} | | | |
| POST | 18496.01 | 3.18 | ERROR |  |  |  |
| POST /v1/inference | 18496.65 | 1.22 | OK |  |  |  |
| POST /v1/inference http receive | 18496.88 | 0.09 | OK |  |  |  |
| mock_llm.inference | 18497.14 | 0.46 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "429: Rate limit exceeded", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 70, in inference\n    raise HTTPException(status_code=429, detail=\"Rate limit exceeded\")\nfastapi.exceptions.HTTPException: 429: Rate limit exceeded\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 18497.68 | 0.14 | OK |  |  |  |
| POST /v1/inference http send | 18497.85 | 0.02 | OK |  |  |  |
| POST | 19065.46 | 671.66 | OK |  |  |  |
| POST /v1/inference | 19066.6 | 669.81 | OK |  |  |  |
| POST /v1/inference http receive | 19066.77 | 0.12 | OK |  |  |  |
| mock_llm.inference | 19067.15 | 668.53 | OK |  |  |  |
| POST /v1/inference http send | 19735.96 | 0.33 | OK |  |  |  |
| POST /v1/inference http send | 19736.35 | 0.05 | OK |  |  |  |
| stage.tool_execution | 19737.92 | 299.27 | OK | tool_execution |  |  |
| tool.search | 19738.13 | 169.08 | OK |  |  |  |
| tool.database_lookup | 19907.27 | 107.14 | OK |  |  |  |
| tool.calculator | 20014.47 | 22.6 | OK |  |  |  |
| stage.summarize | 20037.26 | 1576.75 | OK | summarize | 108 | 294 |
| llm_call | 20037.39 | 1576.27 | OK | summarize | 108 | 294 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 1} | | | |
| POST | 20037.68 | 2.51 | ERROR |  |  |  |
| POST /v1/inference | 20038.43 | 1.25 | ERROR |  |  |  |
| POST /v1/inference http receive | 20038.55 | 0.07 | OK |  |  |  |
| mock_llm.inference | 20038.94 | 0.45 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 20039.47 | 0.15 | ERROR |  |  |  |
| POST /v1/inference http send | 20039.65 | 0.03 | OK |  |  |  |
| POST | 20631.04 | 982.02 | OK |  |  |  |
| POST /v1/inference | 20631.83 | 980.54 | OK |  |  |  |
| POST /v1/inference http receive | 20631.96 | 0.07 | OK |  |  |  |
| mock_llm.inference | 20632.21 | 979.72 | OK |  |  |  |
| POST /v1/inference http send | 21612.11 | 0.2 | OK |  |  |  |
| POST /v1/inference http send | 21612.34 | 0.02 | OK |  |  |  |
| stage.validation | 21614.1 | 758.85 | OK | validation | 84 | 119 |
| llm_call | 21614.44 | 758.26 | OK | validation | 84 | 119 |
| event | | | {"event": "retry_attempt", "error.type": "LLM returned 500", "http.status_code": 500, "retry.attempt": 1} | | | |
| POST | 21614.97 | 2.51 | ERROR |  |  |  |
| POST /v1/inference | 21615.86 | 1.04 | ERROR |  |  |  |
| POST /v1/inference http receive | 21615.97 | 0.06 | OK |  |  |  |
| mock_llm.inference | 21616.2 | 0.43 | ERROR |  |  |  |
| event | | | {"event": "exception", "exception.escaped": "False", "exception.message": "500: Internal LLM error", "exception.stacktrace": "Traceback (most recent call last):\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 590, in use_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/sdk/trace/__init__.py\", line 1108, in start_as_current_span\n    yield span\n  File \"/usr/local/lib/python3.12/site-packages/opentelemetry/trace/__init__.py\", line 453, in start_as_current_span\n    yield span\n  File \"/app/src/mock_llm_server.py\", line 64, in inference\n    raise HTTPException(status_code=500, detail=\"Internal LLM error\")\nfastapi.exceptions.HTTPException: 500: Internal LLM error\n", "exception.type": "fastapi.exceptions.HTTPException"} | | | |
| POST /v1/inference http send | 21616.7 | 0.15 | ERROR |  |  |  |
| POST /v1/inference http send | 21616.87 | 0.02 | OK |  |  |  |
| POST | 22268.49 | 103.82 | OK |  |  |  |
| POST /v1/inference | 22269.53 | 102.27 | OK |  |  |  |
| POST /v1/inference http receive | 22269.73 | 0.12 | OK |  |  |  |
| mock_llm.inference | 22270.13 | 101.2 | OK |  |  |  |
| POST /v1/inference http send | 22371.53 | 0.2 | OK |  |  |  |
| POST /v1/inference http send | 22371.77 | 0.03 | OK |  |  |  |
| POST /tasks http send | 22373.32 | 0.14 | OK |  |  |  |
| POST /tasks http send | 22373.49 | 0.03 | OK |  |  |  |
