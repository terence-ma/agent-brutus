"""
agentbrutus.api.server
FastAPI server exposing the Brutus validation pipeline.
"""

from __future__ import annotations

import os
from typing import Optional

from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel

from agentbrutus.core.pipeline import validate, Verdict


app = FastAPI(
    title="Agent Brutus",
    description="Pre-flight adversarial validation for autonomous agent plans.",
    version="0.1.0",
)


class ValidateRequest(BaseModel):
    proposal: str
    context: str = ""
    domain: str = "agentic-workflow"
    strict: bool = False
    format: str = "json"   # json | markdown


class ValidateResponse(BaseModel):
    verdict: str
    score: float
    passed: bool
    summary: str
    fatal_failures: list[str]
    cascade_risks: list[str]
    required_revisions: list[str]
    integrity_violations: list[str]


@app.get("/health")
def health():
    return {"status": "ok", "service": "agent-brutus"}


@app.post("/validate")
def validate_proposal(
    request: ValidateRequest,
    x_api_key: Optional[str] = Header(None),
):
    api_key = x_api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="No API key provided. Set X-Api-Key header or ANTHROPIC_API_KEY env var."
        )

    try:
        verdict = validate(
            proposal=request.proposal,
            context=request.context,
            domain=request.domain,
            strict=request.strict,
            api_key=api_key,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if request.format == "markdown":
        return PlainTextResponse(verdict.to_markdown())

    return JSONResponse(verdict.to_dict())


@app.post("/validate/quick")
def validate_quick(request: ValidateRequest, x_api_key: Optional[str] = Header(None)):
    """Returns only the verdict, score, and summary — no full step analysis."""
    api_key = x_api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise HTTPException(status_code=401, detail="No API key provided.")

    try:
        verdict = validate(
            proposal=request.proposal,
            context=request.context,
            domain=request.domain,
            strict=request.strict,
            api_key=api_key,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "verdict": verdict.verdict.value,
        "score": verdict.score,
        "passed": verdict.passed,
        "summary": verdict.summary,
        "required_revisions": verdict.required_revisions,
    }
