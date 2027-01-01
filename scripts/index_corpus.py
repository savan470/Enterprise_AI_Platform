"""Submit canonical sources through the authenticated local service. No Qdrant access."""
import json
import time
from pathlib import Path

import httpx

from app.config import Settings
from app.rag.parse import MIME, digest
from scripts.build_corpus import BASE, MANIFEST


def main():
    rows = json.loads(MANIFEST.read_text())
    headers = {"x-api-key": Settings().operator_api_key.get_secret_value()}
    with httpx.Client(base_url="http://127.0.0.1:8000", headers=headers, trust_env=False,
                      timeout=150) as client:
        count = duplicates = 0
        for i, row in enumerate(rows, 1):
            name = row["filename"]
            if Path(name).name != name:
                raise ValueError("Unsafe source")
            payload = (BASE / name).read_bytes()
            if digest(payload) != row["sha256"]:
                raise ValueError("Corpus changed")
            for attempt in range(3):
                response = client.post("/documents/ingest",
                    data={key: row[key] for key in ("section","date")},
                    files={"file": (name, payload, MIME[row["format"]])})
                if response.status_code != 429:
                    break
                time.sleep(min(61, int(response.headers.get("Retry-After", "60")) + .1))
            if response.status_code not in (200,201):
                raise RuntimeError(f"Failed {name} HTTP {response.status_code}")
            result = response.json()
            assert result["document_id"] == row["document_id"]
            count += result["chunks"]
            duplicates += result["duplicate"]
            if i % 10 == 0:
                print(i, "sources", count, "chunks", duplicates, "duplicates", flush=True)
        print("active", result["generation"])


if __name__ == "__main__":
    main()
