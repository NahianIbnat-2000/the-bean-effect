"""CI guard: fail if any tracked file looks like restricted source data.

Checks every file git tracks (or every file under the repo if git is absent)
for YouTube comment/user field names, IMDb rating columns and raw Bronze
payloads from restricted sources.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKERS = [b'"textDisplay"', b'"authorDisplayName"', b'"authorChannelId"', b"averageRating\tnumVotes",
           b'"source_id": "youtube_default"', b'"source_id": "imdb"', b'"source_id": "youtube_researcher"']
SKIP = {"scripts/check_repo_for_restricted_data.py", "compliance/export_guard.py"}
SKIP_DIRS = ("tests/", "docs/", "configs/", "ingestion/", "compliance/")


def tracked() -> list[Path]:
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        files = [ROOT / l for l in out.splitlines() if l]
        if files:
            return files
    except Exception:
        pass
    return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]


def main() -> int:
    bad = []
    for p in tracked():
        rel = p.relative_to(ROOT).as_posix()
        if rel in SKIP or rel.startswith(SKIP_DIRS) or not p.exists():
            continue
        data = p.read_bytes()
        hits = [m.decode(errors="ignore") for m in MARKERS if m in data]
        if hits:
            bad.append((rel, hits))
    for rel, hits in bad:
        print(f"RESTRICTED MARKER {hits} in {rel}")
    print(f"checked; {len(bad)} offending files")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
