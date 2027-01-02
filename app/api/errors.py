from uuid import UUID

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

ERRORS = {
    401: ("UNAUTHORIZED", "Invalid API key"),
    403: ("FORBIDDEN", "Access denied"),
    404: ("NOT_FOUND", "Resource not found"),
    405: ("METHOD_NOT_ALLOWED", "Method not allowed"),
    409: ("BUDGET_EXCEEDED", "Request budget exceeded"),
    413: ("BODY_TOO_LARGE", "Request body too large"),
    415: ("UNSUPPORTED_MEDIA_TYPE", "Unsupported media type"),
    422: ("INVALID_INPUT", "Invalid input"),
    429: ("RATE_LIMITED", "Too many requests"),
    500: ("INTERNAL_ERROR", "Unexpected error"),
    502: ("UPSTREAM_ERROR", "Provider response unavailable or invalid"),
    503: ("UNAVAILABLE", "Dependency unavailable"),
    504: ("TIMEOUT", "Operation timed out"),
}


class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: UUID
    retryable: bool


class ErrorEnvelope(BaseModel):
    error: ErrorDetail


def failure(request: Request, status: int, retry_after: int = 0) -> JSONResponse:
    code, message = ERRORS.get(status, ERRORS[500])
    if status == 409 and (getattr(request.state, "conflict", False)
                          or request.scope["path"] == "/documents/ingest"):
        code, message = "CONFLICT", "Operation conflicts with current state"
    if status == 422 and getattr(request.state, "no_text", False):
        code, message = "NO_TEXT", "No extractable PDF text. Supply a text-layer PDF or plain text."
    request.state.failure_code = code
    payload = ErrorEnvelope(error=ErrorDetail(
        code=code, message=message, request_id=request.state.request_id,
        retryable=status in (429, 502, 503),
    ))
    headers = {"Retry-After": str(retry_after)} if retry_after else {}
    return JSONResponse(payload.model_dump(mode="json"), status_code=status, headers=headers)
