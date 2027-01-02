"""A mock task flag for the isolated demo ticket only."""
from dataclasses import dataclass
import json
from pathlib import Path

import requests

from app.data.sources import utc_now

TODO = "https://jsonplaceholder.typicode.com/todos/1"


def todo_flag(todo_id):
    if type(todo_id) is not int or not 1 <= todo_id <= 200:
        raise ValueError
    url = TODO.rsplit("/", 1)[0] + "/" + str(todo_id)
    response = requests.get(url, timeout=(2, 5), allow_redirects=False)
    response.raise_for_status()
    if response.status_code != 200:
        raise ValueError
    item = response.json()
    if (not isinstance(item, dict) or type(item.get("id")) is not int
            or item["id"] != todo_id or type(item.get("completed")) is not bool):
        raise ValueError
    return dict(source=url, completed=item["completed"])


@dataclass
class Enricher:
    cache: Path

    def task(self, offline=False):
        reason = "offline"
        if not offline:
            for attempt in range(2):
                try:
                    item = todo_flag(1)
                    data = dict(url=TODO, fetched_utc=utc_now(), completed=item["completed"])
                    self.cache.write_text(json.dumps(data))
                    return dict(data, status="fresh")
                except requests.HTTPError as exc:
                    status = exc.response.status_code
                    reason = f"HTTP {status}"
                    if status != 429 and not 500 <= status < 600:
                        break
                except (requests.Timeout, requests.ConnectionError) as exc:
                    reason = type(exc).__name__
                except (ValueError, requests.RequestException):
                    reason = "invalid response"
                    break
        try:
            saved = json.loads(self.cache.read_text())
            if (saved["url"] == TODO and type(saved["completed"]) is bool
                    and isinstance(saved["fetched_utc"], str)):
                return dict(url=TODO, status="stale", reason=reason,
                            completed=saved["completed"], fetched_utc=saved["fetched_utc"])
        except (OSError, KeyError, TypeError, ValueError):
            pass
        return dict(url=TODO, status="missing", reason=reason, completed=None, fetched_utc=None)
