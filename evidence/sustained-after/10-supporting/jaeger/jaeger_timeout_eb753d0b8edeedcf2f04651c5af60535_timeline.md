# Trace eb753d0b8edeedcf2f04651c5af60535 (timeout)

| operation | start_ms | dur_ms | status | stage | in_tok | out_tok |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| POST /tasks | 0.0 | 5001.35 | ERROR |  |  |  |
| POST /tasks http receive | 0.43 | 0.01 | OK |  |  |  |
| queue_wait | 0.9 | 4999.7 | ERROR | queue_wait |  |  |
| POST /tasks http send | 5001.08 | 0.2 | ERROR |  |  |  |
| POST /tasks http send | 5001.32 | 0.03 | OK |  |  |  |
