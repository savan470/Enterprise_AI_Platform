from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from app.api.health import require_empty_body

router = APIRouter()
REPORT = Path("reports")
SUMMARY = Path("data/processed/analytics.json")
CHARTS = {"retail": ["monthly"], "telco": ["contract", "tenure", "charges"]}
CHARTS["all"] = CHARTS["retail"] + CHARTS["telco"] + ["categories"]


class Analytics(BaseModel):
    customers: int = Field(ge=0)
    gross_gbp: float | None = Field(ge=0, allow_inf_nan=False)
    employees: int | None = Field(ge=0)
    tickets: int | None = Field(ge=0)
    charts: list[str]
    chart_png_base64: dict[str, str]


def read_report(db, source):
    if not db.ready() or not (REPORT / "eda.md").is_file():
        raise HTTPException(503)
    try:
        summary = json.loads(SUMMARY.read_text())
        counts = summary["counts"]
        images = {}
        for name in CHARTS[source]:
            image = (REPORT / "charts" / f"{name}.png").read_bytes()
            if sha256(image).hexdigest() != summary["hashes"][name]:
                raise ValueError
            images[name] = b64encode(image).decode("ascii")
        return Analytics(
            customers=counts[source] if source != "all" else counts["retail"] + counts["telco"],
            gross_gbp=None if source == "telco" else summary["gross_gbp"],
            employees=counts["employees"] if source == "all" else None,
            tickets=counts["tickets"] if source == "all" else None,
            charts=CHARTS[source], chart_png_base64=images,
        )
    except (KeyError, TypeError, OSError, ValueError):
        raise HTTPException(503) from None


@router.get("/analytics")
async def analytics(request: Request, source: Literal["retail", "telco", "all"] = "all") -> Analytics:
    if request.state.actor != "operator":
        raise HTTPException(403)
    if set(request.query_params) - {"source"} or len(request.query_params.getlist("source")) > 1:
        raise HTTPException(422)
    await require_empty_body(request)
    return await run_in_threadpool(read_report, request.app.state.db, source)
