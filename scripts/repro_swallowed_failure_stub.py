"""ENGINEERED REPRODUCTION — not organic load.

Selective LLM stub: plan/validation succeed; summarize always returns HTTP 500
so agent-service exhausts retries and hits the empty-text COMPLETED path.
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="swallowed-failure stub")

class Req(BaseModel):
    prompt: str = Field(..., min_length=1)
    max_tokens: int = 512

@app.post("/v1/inference")
async def inference(req: Req):
    p = req.prompt
    if p.startswith("Summarise results") or p.startswith("Summarize results"):
        raise HTTPException(status_code=500, detail="engineered summarize failure")
    words = max(1, len(p.split()))
    return {
        "text": f"stub-ok:{p[:40]}",
        "prompt_tokens": words * 2,
        "completion_tokens": min(50, req.max_tokens),
        "model": "stub",
    }

@app.get("/health")
async def health():
    return {"status": "ok"}
