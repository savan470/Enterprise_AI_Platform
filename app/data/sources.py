"""Versioned public snapshots with local integrity receipts."""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import pandas as pd
import requests


@dataclass(frozen=True)
class Source:
    url: str
    license: str
    kind: str
    columns: str


SOURCES = {
    "telco.csv": Source(
        "https://raw.githubusercontent.com/IBM-Labs/telco-customer-churn-on-icp4d/d5371f5d83a446ad5673cbcca3b814b926491f8a/data/Telco-Customer-Churn.csv",
        "IBM Labs repository Apache-2.0, dataset terms not separately confirmed",
        "public sample", "customerID tenure MonthlyCharges TotalCharges Contract InternetService Churn"),
    "hr.csv": Source(
        "https://raw.githubusercontent.com/sg2403gupta/IBM-HR-Employees-Analytics-Dashboard/f82d9eb28bd4a26fb8e410f035f0e3871745c1a0/Original-Dataset/WA_Fn-UseC_-HR-Employee-Attrition.csv",
        "IBM HR mirror by sg2403gupta, no repository license declared, local only",
        "synthetic sample", "EmployeeNumber Department JobRole"),
    "bitext.csv": Source(
        "https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset/resolve/430d1a89bd93bd1fa23c16f29dd53e73f0087443/Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv",
        "Bitext CDLA-Sharing-1.0", "synthetic support", "instruction category intent"),
    "retail.xlsx": Source(
        "https://raw.githubusercontent.com/mrinmaisharma/Online-Retail-Dataset/86f29b80be8887d6af5c5b603864e7cf2fe3caf0/OnlineRetail.xlsx",
        "Daqing Chen, UCI Online Retail, doi:10.24432/C5BW33, CC BY 4.0",
        "transactions", "InvoiceNo StockCode Quantity InvoiceDate UnitPrice CustomerID Country"),
}

HASHES = {
    "bitext.csv": "6f81102b0100b97b8468eb04368033a23206bf1fde9d53500d5806ec1001a434",
    "hr.csv": "e9f55fbf0a5c058306225d131311e135379d82ad0c94c33738ec75b9a179db9c",
    "telco.csv": "16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91",
    "retail.xlsx": "43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d",
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def snapshot(folder: Path, name: str, offline: bool):
    source = SOURCES[name]
    path = folder / name
    receipt = folder / (name + ".json")
    if not path.exists() and not offline:
        try:
            response = requests.get(source.url, timeout=(5, 90))
            response.raise_for_status()
            payload = response.content
        except requests.RequestException as exc:
            raise ValueError(f"{type(exc).__name__} downloading {source.url} to {path}") from None
        if sha256(payload).hexdigest() != HASHES[name]:
            raise ValueError(f"Unexpected digest for {source.url} at {path}")
        meta = dict(url=source.url, fetched_utc=utc_now(),
                    sha256=sha256(payload).hexdigest(), bytes=len(payload),
                    download_sha256=sha256(response.content).hexdigest())
        path.write_bytes(payload)
        receipt.write_text(json.dumps(meta, indent=2))
    if not path.exists() or not receipt.exists():
        raise ValueError(f"Missing snapshot or receipt for {source.url} at {path}")
    meta = json.loads(receipt.read_text())
    if (meta["url"] != source.url or meta["sha256"] != HASHES[name]
            or meta["sha256"] != sha256(path.read_bytes()).hexdigest()):
        raise ValueError(f"Snapshot mismatch for {source.url} at {path}")
    if name == "retail.xlsx":
        meta["original_url"] = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
    return meta


class SourceReader:
    def read(self, path: Path, columns: str):
        data = self.load(path)
        fields = columns.split()
        missing = set(fields) - set(data)
        if missing:
            raise ValueError(f"{path.name} missing fields {sorted(missing)}")
        if data.empty:
            raise ValueError(f"Empty input {path.name}")
        return data[fields].copy()

    def load(self, path):
        raise NotImplementedError


class CSVReader(SourceReader):
    def load(self, path):
        return pd.read_csv(path, dtype=str, keep_default_na=False)


class ExcelReader(SourceReader):
    def load(self, path):
        return pd.read_excel(BytesIO(path.read_bytes()), engine="openpyxl", keep_default_na=False)


class JsonReader(SourceReader):
    def load(self, path):
        rows = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise ValueError("Expected a JSON array of objects")
        return pd.DataFrame(rows)


def read_sources(folder: Path, offline=False):
    folder.mkdir(parents=True, exist_ok=True)
    frames, manifest = {}, {}
    for name, source in sorted(SOURCES.items()):
        meta = snapshot(folder, name, offline)
        reader = ExcelReader() if name.endswith(".xlsx") else CSVReader()
        frame = reader.read(folder / name, source.columns)
        if name == "bitext.csv":
            subset = folder / "support.json"
            frame.to_json(subset, orient="records", force_ascii=False)
            frame = JsonReader().read(subset, source.columns)
            meta["subset_sha256"] = sha256(subset.read_bytes()).hexdigest()
        manifest[name] = dict(meta, rows=len(frame), columns=list(frame),
                              license=source.license, source_type=source.kind)
        frames[Path(name).stem] = frame
    return frames, manifest
