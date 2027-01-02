"""Bound request bytes before decoding, then score only registered records."""
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.ml.registry import ChurnResult, RevenueResult, SegmentResult

router = APIRouter(prefix="/predict")
MAX_BODY = 2048


class Customer(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    customer_id: str = Field(pattern=r"^telco:[A-Za-z0-9_-]{1,74}$")


class Retail(Customer):
    customer_id: str = Field(pattern=r"^retail:[1-9][0-9]{0,72}$")


class Forecast(Retail):
    # Only the November snapshot is out of time for the May-October refit.
    month: Literal["2011-11-01"]


async def read_operator_json(request: Request, schema: type[BaseModel], limit=MAX_BODY):
    return await read_role_json(request, schema, limit, "operator")


async def read_role_json(request, schema, limit, role):
    if request.state.actor != role:
        raise HTTPException(403)
    if request.query_params:
        raise HTTPException(422)
    media = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if media != "application/json":
        raise HTTPException(415)
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            raise HTTPException(413)
        body.extend(chunk)
    try:
        return schema.model_validate_json(body)
    except ValidationError:
        raise HTTPException(422) from None


async def score(request: Request, task: str, schema: type[Customer]):
    record = await read_operator_json(request, schema)
    try:
        result = await run_in_threadpool(request.app.state.registry.predict, task, record.customer_id)
    except KeyError:
        raise HTTPException(404) from None
    except (RuntimeError, ValueError):
        raise HTTPException(503) from None
    request.state.model_version = result.model_version
    return result


@router.post("/churn")
async def churn(request: Request) -> ChurnResult:
    return await score(request, "churn", Customer)


@router.post("/revenue")
async def revenue(request: Request) -> RevenueResult:
    return await score(request, "revenue", Forecast)


@router.post("/segment")
async def segment(request: Request) -> SegmentResult:
    return await score(request, "segment", Retail)
