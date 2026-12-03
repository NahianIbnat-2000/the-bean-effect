import json
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compliance.registry import load_registry  # noqa: E402
from ingestion.common.bronze import write_bronze  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
SECRET = "SYNTHETIC-RESTRICTED-TEXT-7f3a"  # must never appear in audit logs or exports


@pytest.fixture
def registry():
    return load_registry()


@pytest.fixture
def data_root(tmp_path):
    root = tmp_path / "data"
    root.mkdir()
    return root


def make_bronze(data_root: Path, source_id: str, dataset: str, key: str, payload: dict,
                days_ago: int = 0, expires_days: int | None = None):
    extracted = datetime.now(timezone.utc) - timedelta(days=days_ago)
    expires = (extracted + timedelta(days=expires_days)).isoformat() if expires_days else None
    w = write_bronze(data_root, source_id, dataset, key, json.dumps(payload).encode(),
                     request_url=f"https://synthetic.invalid/{key}", http_status=200,
                     run_id="test", policy_version="test", extract_date=extracted.date(),
                     expires_at=expires)
    # backdate extracted_at to simulate age
    meta = json.loads(w.meta_path.read_text())
    meta["extracted_at"] = extracted.isoformat()
    w.meta_path.write_text(json.dumps(meta))
    return w


@pytest.fixture
def real_pageviews_payload():
    return (FIXTURES / "real" / "wikimedia_pageviews_en_Mr._Bean_monthly.json").read_bytes()
