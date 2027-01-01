"""Bound bytes before decoding either accepted input representation."""
import json
from pathlib import Path
import subprocess
import sys

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser
from python_multipart.exceptions import MultipartParseError

from app.llm.document import Analysis, Document

router = APIRouter()
PDF_LIMIT = 5 * 1024 * 1024


async def bounded(request, limit):
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise HTTPException(413)
        yield chunk


def parse_pdf(data, paged=False):
    if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
        raise HTTPException(422)
    try:
        result = subprocess.run(
            [sys.executable, "-I", str(Path(__file__).resolve().parents[1] / "llm" / "pdf.py"),
             *(["--pages"] if paged else [])],
            input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            env={}, timeout=6, check=True)
        return result.stdout.decode("utf-8")
    except subprocess.SubprocessError:
        raise HTTPException(422) from None


async def multipart(request, fields=2):
    # Buffer a bounded message in memory so an oversize upload never creates a spool file.
    parts = [chunk async for chunk in bounded(request, PDF_LIMIT + 32 * 1024)]

    async def stream():
        yield b"".join(parts)
        yield b""

    parser = MultiPartParser(request.headers, stream(), max_files=1, max_fields=fields, max_part_size=8192)
    parser.spool_max_size = PDF_LIMIT + 32 * 1024
    return await parser.parse()


async def upload(request):
    form = await multipart(request)
    try:
        if set(form) != {"file", "required_skills", "kind"}:
            raise HTTPException(422)
        file = form["file"]
        if (not isinstance(file, UploadFile) or file.content_type != "application/pdf"
                or not (file.filename or "").lower().endswith(".pdf")):
            raise HTTPException(415)
        data = await file.read(PDF_LIMIT + 1)
        if len(data) > PDF_LIMIT:
            raise HTTPException(413)
        text = await run_in_threadpool(parse_pdf, data)
        if not text:
            request.state.no_text = True
            raise HTTPException(422)
        return Document(kind=form["kind"], text=text, required_skills=json.loads(form["required_skills"]))
    finally:
        await form.close()


@router.post("/analyze/document")
async def document(request: Request) -> Analysis:
    if request.state.actor != "operator":
        raise HTTPException(403)
    if request.query_params:
        raise HTTPException(422)
    media = request.headers.get("content-type", "").split(";")[0].strip().lower()
    try:
        if media == "application/json":
            raw = b"".join([chunk async for chunk in bounded(request, 180_000)])
            doc = Document.model_validate_json(raw)
        elif media == "multipart/form-data":
            doc = await upload(request)
        else:
            raise HTTPException(415)
    except (ValueError, TypeError, MultiPartException, MultipartParseError, RecursionError):
        raise HTTPException(422) from None
    return await request.app.state.generation.analyze(doc, request)
