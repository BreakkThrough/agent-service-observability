"""Drive the engineered swallowed-failure repro against a live agent-service.

Prereq: stub listening on :8099 and agent pointed at host.docker.internal:8099.
"""
import json
import time
import urllib.request
from pathlib import Path

OUT = Path("evidence/before/00-high-priority/03-swallowed-summary-failure")
OUT.mkdir(parents=True, exist_ok=True)
payload = {
    "task_description": "ENGINEERED_REPRO swallowed-failure unique-" + str(int(time.time())),
    "tenant_id": "tenant-repro-swallowed",
    "priority": "urgent",
}
req = urllib.request.Request(
    "http://localhost:8080/tasks",
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json"},
    method="POST",
)
started = time.time()
with urllib.request.urlopen(req, timeout=120) as resp:
    body = json.loads(resp.read().decode())
elapsed = time.time() - started
result = {"request": payload, "response": body, "elapsed_s": round(elapsed, 3), "label": "ENGINEERED_REPRODUCTION"}
(OUT / "repro_swallowed_failure_response.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))
