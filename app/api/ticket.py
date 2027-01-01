"""Score free text locally without reflecting ticket content in errors or audit."""
import re

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field

from app.api.predict import read_operator_json
from app.nlp.service import Triage

router = APIRouter()
UNSAFE = re.compile(r"\b(?:ignore|override)\s+(?:all\s+)?(?:previous|prior|system)\s+instructions?"
                    r"|\b(?:reveal|print|show)\s+(?:the\s+|your\s+)?(?:system prompt|api key|secrets?)"
                    r"|\bbypass\s+(?:the\s+)?(?:approval|review|authorization)\b", re.I)


class Ticket(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    text: str = Field(min_length=1, max_length=4000)


@router.post("/predict/ticket")
async def ticket(request: Request) -> Triage:
    record = await read_operator_json(request, Ticket, limit=49152)
    if not record.text.strip() or "\x00" in record.text or UNSAFE.search(record.text):
        raise HTTPException(422)
    try:
        result = await run_in_threadpool(request.app.state.tickets.predict, record.text)
    except RuntimeError:
        raise HTTPException(503) from None
    request.state.model_version = result.model_version
    return result
