"""Run from the repository root with the .core interpreter."""
import argparse
import json
from pathlib import Path

import psycopg

from app.config import MigrationSettings
from app.data.pipeline import prepare
from app.data.report import ReportWriter, load_eda
from app.db.ingestion import publish


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--demo", action="store_true", help="Isolated file-only fixtures")
    args = parser.parse_args()
    output = Path("data/demo" if args.demo else "data/processed")
    reports = output / "reports" if args.demo else Path("reports")
    tables, manifest = prepare(args.raw_dir, output, args.seed, args.offline, args.demo)
    if not args.demo:
        try:
            publish(MigrationSettings().migration_database_url.get_secret_value(), tables)
        except psycopg.Error as exc:
            raise SystemExit(f"Database load rolled back ({type(exc).__name__})") from None
    ReportWriter(output, reports).render(*load_eda(output))
    print("Demo only" if args.demo else "Public snapshots", json.dumps(manifest["counts"]))
    print("Join checks", json.dumps(manifest["joins"]))


if __name__ == "__main__":
    main()
