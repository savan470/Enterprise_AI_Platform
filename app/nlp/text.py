"""Local ticket features and deterministic rules. Offsets always refer to raw input."""
import re
import unicodedata
from datetime import date

from app.security.redaction import redact

NAME = re.compile(
    r"(?i:\b(?:(?:my\s+)?(?:full\s+)?name\s*(?:is\b|[:=])|i\s+am\s+called\b))\s*"
    r"([^\W\d_]+(?:['’-][^\W\d_]+)*(?:[ \t]+(?!(?i:and|i|please|can|need|from|for|urgent)\b)"
    r"[^\W\d_]+(?:['’-][^\W\d_]+)*){0,3})")
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
MONEY = re.compile(r"(?<!\w)(?:INR|USD|EUR|GBP|Rs\.?|[₹$€£])\s*"
                   r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?(?!\w|[.,]\d)", re.I)
SLOTS = re.compile(r"\{\{[^{}]*\}\}|\[redacted\]|#[\w-]+|\b\w*\d[\w-]*\b", re.I)
CRITICAL = re.compile(r"\b(?:fraud(?:ulent)?|outage|hacked|unauthori[sz]ed|"
                      r"(?:system|site|service|server) (?:is )?down)\b")
URGENT = re.compile(r"\b(?:urgently?|urgent|asap|immediately|immediate|emergency)\b")
CUES = {w: 1 for w in "happy pleased great good love thanks excellent satisfied helpful".split()}
CUES.update({w: -1 for w in "angry upset bad terrible hate disappointed unhappy poor frustrated awful".split()})


def entities(text):
    result = []
    for kind, pattern, group in (("person", NAME, 1), ("date", DATE, 0), ("money", MONEY, 0)):
        for match in pattern.finditer(text):
            value = match[group]
            if kind == "date":
                try:
                    date.fromisoformat(value)
                except ValueError:
                    continue
            start, end = match.span(group)
            result.append(dict(type=kind, value="[REDACTED]" if group else value,
                               start=start, end=end))
    return sorted(result, key=lambda e: e["start"])


def normalize(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    for pattern in (NAME, MONEY, DATE):
        text = pattern.sub(" slot ", text)
    text = SLOTS.sub(" slot ", redact(text))
    return " ".join(re.findall(r"[^\W_]+", text))


def rules(text):
    lower = text.casefold().replace("’", "'")
    priority = ("critical" if CRITICAL.search(lower) else
                "urgent" if URGENT.search(lower) else "standard")
    score = 0
    for clause in re.split(r"[.!?,;\n]", lower):
        words = re.findall(r"[\w']+", clause)
        for i, word in enumerate(words):
            if word in CUES:
                negated = any(w in {"not", "never", "no"} or w.endswith("n't")
                              for w in words[max(0, i-2):i])
                score += CUES[word] * (-1 if negated else 1)
    sentiment = "positive" if score > 0 else "negative" if score < 0 else "neutral"
    return dict(priority=priority, sentiment=sentiment, entities=entities(text),
                rules=["priority", "sentiment", "entities"])
