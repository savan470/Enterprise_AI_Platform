"""Best-effort masking for synthetic text. Never log arbitrary inputs."""
import re

_PATTERNS = (
    re.compile(r"[\w.+-]+@[\w.-]+\.\w+"),
    re.compile(r"(?<!\d)\+?(?:\d[ .()\-]*){6,18}\d(?!\d)"),
    re.compile(r"\b(?:full\s+)?name\s*[:=]\s*[^\n,.;!?]+", re.I),
)


def redact(text: str) -> str:
    for pattern in _PATTERNS:
        text = pattern.sub("[REDACTED]", text)
    return text
