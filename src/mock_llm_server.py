"""Mock LLM inference server.

Simulates real-world unreliability:
  - ~10% HTTP 500 errors
  - ~5% HTTP 429 rate-limit responses
  - ~5% extreme latency (>5 s)
  - Normal latency 100 ms – 1 s

This unreliability is INTENTIONAL and is NOT one of the hidden issues.
Participates in the same distributed trace via OTel FastAPI instrumentation.
"""

from __future__ import annotations

import asyncio
import logging
import random
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.observability import SpanAttr, get_tracer, init_observability, shutdown_observability

logger = logging.getLogger(__name__)
tracer = get_tracer(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    shutdown_observability()


app = FastAPI(title="Mock LLM Server", lifespan=lifespan)

init_observability(app)


class InferenceRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=100_000)
    max_tokens: int = Field(default=512, ge=1, le=8_192)


class InferenceResponse(BaseModel):
    text: str
    prompt_tokens: int
    completion_tokens: int
    model: str = "mock-gpt-4"


@app.post("/v1/inference", response_model=InferenceResponse)
async def inference(req: InferenceRequest):
    roll = random.random()
    prompt_length = len(req.prompt)

    with tracer.start_as_current_span("mock_llm.inference") as span:
        span.set_attribute(SpanAttr.PROMPT_LENGTH, prompt_length)

        # ~10% server error
        if roll < 0.10:
            _log_fault("500", prompt_length)
            span.set_attribute(SpanAttr.FAULT_BRANCH, "500")
            raise HTTPException(status_code=500, detail="Internal LLM error")

        # ~5% rate limit
        if roll < 0.15:
            _log_fault("429", prompt_length)
            span.set_attribute(SpanAttr.FAULT_BRANCH, "429")
            raise HTTPException(status_code=429, detail="Rate limit exceeded")

        # ~5% extreme latency
        if roll < 0.20:
            _log_fault("slow", prompt_length)
            span.set_attribute(SpanAttr.FAULT_BRANCH, "slow")
            await asyncio.sleep(random.uniform(5, 10))
        else:
            _log_fault("ok", prompt_length)
            span.set_attribute(SpanAttr.FAULT_BRANCH, "ok")
            await asyncio.sleep(random.uniform(0.1, 1.0))

        prompt_tokens = max(1, len(req.prompt.split()) * 2)
        # Cap completion tokens so response size stays bounded
        completion_tokens = random.randint(50, min(req.max_tokens, 512))

        # Do not echo the full prompt back (limits log/response leakage)
        preview = req.prompt[:80]
        return InferenceResponse(
            text=f"Mock response for: {preview}",
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )


def _log_fault(branch: str, prompt_length: int) -> None:
    logger.info(
        "mock_llm.fault_branch",
        extra={
            "event": "mock_llm.fault_branch",
            "fault_branch": branch,
            "prompt_length": prompt_length,
        },
    )


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8081)
