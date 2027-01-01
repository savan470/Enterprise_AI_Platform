"""Generate local credentials once, without printing values or overwriting .env."""
import argparse
import os
from pathlib import Path
from secrets import token_urlsafe


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--compose-network", action="store_true")
    args = parser.parse_args()
    host = "db:5432" if args.compose_network else "127.0.0.1:15432"
    admin, runtime = token_urlsafe(32), token_urlsafe(32)
    values = {
        "POSTGRES_PASSWORD": admin,
        "APP_DB_PASSWORD": runtime,
        "MIGRATION_DATABASE_URL": f"postgresql://postgres:{admin}@{host}/yoho",
        "DATABASE_URL": f"postgresql://yoho_app:{runtime}@{host}/yoho",
        "OPERATOR_API_KEY": token_urlsafe(32),
        "REVIEWER_API_KEY": token_urlsafe(32),
    }
    template = Path(".env.example").read_text().splitlines()
    with open(".env", "x", opener=lambda path, flags: os.open(path, flags, 0o600)) as env:
        for line in template:
            name = line.split("=")[0]
            print(line + values.get(name, ""), file=env)


if __name__ == "__main__":
    main()
