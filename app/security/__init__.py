from collections import deque
from hmac import compare_digest
from math import ceil
from time import monotonic

from app.config import Settings


def authenticate(keys: list[str], settings: Settings) -> str | None:
    key = keys[0].encode() if len(keys) == 1 else b""
    operator = compare_digest(key, settings.operator_api_key.get_secret_value().encode())
    reviewer = compare_digest(key, settings.reviewer_api_key.get_secret_value().encode())
    if operator:
        return "operator"
    if reviewer:
        return "reviewer"
    return None


class RateLimits:
    """Single event loop. Each sliding-window check runs without yielding."""

    def __init__(self, clock=monotonic):
        self.clock = clock
        self.windows: dict[str, deque] = {}

    def check(self, identity: str, *, generation: bool = False) -> int:
        limits = [(identity, 30)]
        if generation:
            limits.append(("generation:" + identity, 5))
        return self._charge(limits)

    def check_generation(self, identity):
        """Additional generation check after parsing optional search flags."""
        return self._charge([("generation:" + identity, 5)])

    def _charge(self, limits):
        now = self.clock()
        for name, window in list(self.windows.items()):
            while window and window[0] <= now - 60:
                window.popleft()
            if not window:
                del self.windows[name]
        retry = 0
        for name, cap in limits:
            window = self.windows.setdefault(name, deque())
            if len(window) >= cap:
                retry = max(retry, ceil(window[0] + 60 - now))
        if not retry:
            for name, _ in limits:
                self.windows[name].append(now)
        return retry
