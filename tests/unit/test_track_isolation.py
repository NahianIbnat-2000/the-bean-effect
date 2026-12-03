"""Track A must not depend on Track B (ADR-0006)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRACK_A_DIRS = [ROOT / "dbt" / "models" / d for d in ("staging", "silver", "gold")]
TRACK_A_PY = [ROOT / "ingestion" / d for d in ("wikimedia", "wikidata", "tvmaze")] + [ROOT / "transformations"]
BANNED = re.compile(r"youtube|track_b|google_trends", re.IGNORECASE)


def test_track_a_sql_has_no_track_b_references():
    offenders = [p for d in TRACK_A_DIRS for p in d.rglob("*.sql") if BANNED.search(p.read_text())]
    assert not offenders, offenders


def test_track_a_python_has_no_track_b_imports():
    pat = re.compile(r"^\s*(from|import)\s+ingestion\.youtube", re.M)
    offenders = [p for d in TRACK_A_PY for p in d.rglob("*.py") if pat.search(p.read_text())]
    assert not offenders, offenders
