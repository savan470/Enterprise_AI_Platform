"""Warm the local cache without loading models or executing repository code."""
import logging
from pathlib import Path

from huggingface_hub import snapshot_download
from huggingface_hub.utils import disable_progress_bars

REVISIONS = {
    "distilbert/distilbert-base-uncased": "12040accade4e8a0f71eabdb258fecc2e7e948be",
    "sentence-transformers/all-MiniLM-L6-v2": "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    "cross-encoder/ms-marco-MiniLM-L-6-v2": "233902d25c440f23af6f7d6e94d2946bac0bee0a",
}
FILES = ["config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json",
         "vocab.txt", "special_tokens_map.json", "config_sentence_transformers.json",
         "modules.json", "sentence_bert_config.json", "1_Pooling/config.json"]


def main():
    disable_progress_bars()
    logging.disable(logging.CRITICAL)  # Never log signed download URLs.
    failed = False
    for repo, revision in REVISIONS.items():
        print("Fetching", repo, revision, flush=True)
        try:
            path = Path(snapshot_download(repo, revision=revision, token=False,
                                          allow_patterns=FILES, max_workers=2,
                                          cache_dir="artifacts/hub"))
            required = FILES[:5]
            if repo.startswith("sentence-transformers/"):
                required = FILES
            if not all((path / f).stat().st_size > 0 for f in required):
                raise ValueError("Empty cache file")
        except Exception as exc:
            print("Failed", repo, type(exc).__name__, flush=True)
            failed = True
        else:
            print("Cached", repo, flush=True)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
