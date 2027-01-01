"""Strict offline readers for one shared, sanitized staff corpus."""
import csv
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import PurePosixPath
import re
from uuid import NAMESPACE_URL, uuid5
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn
from fastapi import HTTPException

from app.api.document import PDF_LIMIT, parse_pdf
from app.llm.document import check_safe, clean, masked

MIME = {"pdf": "application/pdf", "txt": "text/plain", "csv": "text/csv",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
SAFE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _().-]{0,100}\.[A-Za-z0-9]{2,4}")


def digest(blob):
    return sha256(blob).hexdigest()


@dataclass(frozen=True)
class Page:
    number: int
    section: str
    department: str
    text: str


def docx_pages(blob):
    if not blob.startswith(b"PK\x03\x04"):
        raise ValueError
    with ZipFile(BytesIO(blob)) as archive:
        items = archive.infolist()
        if len(items) > 512 or sum(x.file_size for x in items) > 20 << 20:
            raise ValueError
        for item in items:
            name = item.filename.casefold()
            if (".." in PurePosixPath(name).parts or name.startswith("/") or "\\" in name
                    or "vbaproject" in name or "embeddings/" in name or item.flag_bits & 1):
                raise ValueError
            if name.endswith((".xml", ".rels")):
                xml = archive.read(item).lower()
                if any(x in xml for x in (b"<!doctype", b"<!entity", b"macroenabled",
                                          b' targetmode="external"', b"<w:instrtext")):
                    raise ValueError
    doc = Document(BytesIO(blob))
    parts = []
    for element in doc.element.body.iter():
        if element.tag == qn("w:t"):
            parts.append(element.text or "")
        elif element.tag == qn("w:br"):
            parts.append("\f" if element.get(qn("w:type")) == "page" else "\n")
        elif element.tag in (qn("w:p"), qn("w:tab")):
            parts.append("\n")
    return "".join(parts).split("\f")


def csv_pages(text):
    rows = []
    for row in csv.reader(StringIO(text), strict=True):
        if len(rows) >= 3001 or not 2 <= len(row) <= 60:
            raise ValueError
        rows.append(row)
    if len(rows) < 2:
        raise ValueError
    if any(len(row) != len(rows[0]) or any(
            cell.lstrip().startswith(("=", "+", "-", "@")) for cell in row) for row in rows):
        raise ValueError
    for start in range(1, len(rows), 30):
        yield "\n".join("\n".join(f"{k}: {v}" for k, v in zip(rows[0], row))
                         for row in rows[start:start + 30])


def parse(filename, blob, section, effective, media=None):
    if not SAFE.fullmatch(filename) or ".." in filename or masked(filename) != filename:
        raise HTTPException(422)
    ext = filename.rsplit(".", 1)[1].lower()
    if ext not in MIME or (media and media.split(";")[0] not in (MIME[ext], "application/octet-stream")):
        raise HTTPException(415)
    if len(blob) > PDF_LIMIT:
        raise HTTPException(413)
    try:
        if (not blob or len(section) > 100 or not clean(section) or masked(section) != section
                or date.fromisoformat(effective).isoformat() != effective):
            raise ValueError
        check_safe(section)
        check_safe(filename)
        if ext == "pdf":
            raw = parse_pdf(blob, paged=True).split("\f")
        elif ext == "docx":
            raw = docx_pages(blob)
        else:
            if blob.startswith((b"%PDF-", b"PK\x03\x04")):
                raise ValueError
            text = blob.decode("utf-8-sig")
            raw = list(csv_pages(text)) if ext == "csv" else text.split("\f")
        if len(raw) > 100 or sum(map(len, raw)) > 200000:
            raise ValueError
        pages = []
        owner = ""
        for number, part in enumerate(raw, 1):
            check_safe(part)
            normalized = clean(part)
            check_safe(normalized)
            if not normalized:
                raise ValueError
            match = re.search(r"(?im)^owner: (HR|IT|Support|Finance|Sales)\b", normalized)
            if match:
                owner = match[1]
            for block in re.split(r"(?im)\n(?=section: )", normalized):
                heading = re.search(r"(?im)^section: (.{1,100})$", block)
                if heading:
                    section = masked(heading[1])
                pages.append(Page(number, section, owner, masked(block)))
        return pages
    except HTTPException:
        raise
    except Exception:
        # Parser exceptions can include private XML, filenames or spreadsheet values.
        raise HTTPException(422) from None


def document_id(blob):
    return str(uuid5(NAMESPACE_URL, "staff/" + digest(blob)))
