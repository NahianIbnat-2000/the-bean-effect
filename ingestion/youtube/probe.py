"""TRACK B: YouTube default-terms probe (metadata and statistics only).

Runs on Nahian's machine with YOUTUBE_API_KEY set. Under default terms:
* every Bronze payload expires 30 days after extraction (Compliance Engine);
* nothing is aggregated for publication, derived, or exported;
* comment TEXT is never requested. Comment availability is inferred from
  video metadata only (statistics.commentCount presence, status.madeForKids).
  The inference rule is an assumption to validate later against
  commentThreads.list once a research permission exists.

Subcommands (Git Bash):
    python -m ingestion.youtube.probe channels      # resolve candidate channels
    python -m ingestion.youtube.probe batch-test    # videos.list with 1/10/25/50/51 IDs
    python -m ingestion.youtube.probe catalogue     # list uploads, count videos
    python -m ingestion.youtube.probe availability  # comment-availability status from metadata
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from compliance.decision import enforce  # noqa: E402
from compliance.registry import load_registry  # noqa: E402
from ingestion.common.bronze import safe_key, write_bronze  # noqa: E402
from ingestion.common.http import PoliteClient  # noqa: E402

API = "https://www.googleapis.com/youtube/v3"
CANDIDATES = ROOT / "configs" / "youtube_channel_candidates.yaml"
SOURCE = "youtube_default"


class YouTubeProbe:
    def __init__(self, api_key: str, data_root: Path, client: Optional[PoliteClient] = None):
        self.key = api_key
        self.data_root = data_root
        self.client = client or PoliteClient(min_interval_s=0.2, max_attempts=3, base_backoff_s=5)
        self.registry = load_registry()
        self.run_id = datetime.now(timezone.utc).strftime("ytprobe_%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:6]
        self.quota_used = 0
        for cat in ("video_metadata", "statistics"):
            enforce(self.registry, SOURCE, cat, "ingest")
            enforce(self.registry, SOURCE, cat, "temp_store")

    def _get(self, method: str, params: dict, dataset: str, cost: int = 1):
        t0 = time.monotonic()
        res = self.client.get(f"{API}/{method}", params={**params, "key": self.key})
        self.quota_used += cost * len(res.records)  # every request, even invalid, costs at least 1
        dur = round(time.monotonic() - t0, 3)
        if res.body is not None:
            exp = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
            safe_params = {k: v for k, v in params.items() if k != "key"}
            write_bronze(self.data_root, SOURCE, dataset,
                         safe_key(method, json.dumps(safe_params, sort_keys=True)),
                         res.body, res.url.split("key=")[0], res.status or 0, self.run_id,
                         self.registry.category(SOURCE, "video_metadata").policy_version,
                         expires_at=exp, extra={"data_category": "video_metadata"})
        body = json.loads(res.body) if res.body else {}
        return res.status, body, dur

    # ---- channels -----------------------------------------------------------
    def channels(self) -> list[dict]:
        cands = yaml.safe_load(CANDIDATES.read_text())["candidates"]
        out = []
        for c in cands:
            params = {"part": "snippet,contentDetails,statistics,brandingSettings",
                      **({"id": c["channel_id"]} if c.get("channel_id") else {"forHandle": c["handle"]})}
            status, body, _ = self._get("channels", params, "video_metadata")
            items = body.get("items", [])
            if not items:
                out.append({"candidate": c.get("label"), "status": status, "found": False})
                continue
            it = items[0]
            out.append({
                "candidate": c.get("label"), "found": True, "channel_id": it["id"],
                "title": it["snippet"]["title"],
                "custom_url": it["snippet"].get("customUrl"),
                "default_language": it["snippet"].get("defaultLanguage"),
                "country": it["snippet"].get("country"),
                "uploads_playlist": it["contentDetails"]["relatedPlaylists"]["uploads"],
                "public_video_count": int(it["statistics"].get("videoCount", 0)),
                "verification_date": datetime.now(timezone.utc).date().isoformat(),
                "ownership_evidence": c.get("ownership_evidence"),
                "ownership_status": "unverified",  # branding is not proof of legal ownership
            })
        return out

    # ---- catalogue ----------------------------------------------------------
    def list_uploads(self, playlist_id: str, limit: Optional[int] = None) -> tuple[list[str], int]:
        ids, token, pages = [], None, 0
        while True:
            params = {"part": "contentDetails", "playlistId": playlist_id, "maxResults": 50}
            if token:
                params["pageToken"] = token
            status, body, _ = self._get("playlistItems", params, "video_metadata")
            pages += 1
            if status != 200:
                break
            ids += [i["contentDetails"]["videoId"] for i in body.get("items", [])]
            token = body.get("nextPageToken")
            if not token or (limit and len(ids) >= limit):
                break
        return ids, pages

    # ---- batch test -----------------------------------------------------------
    def batch_test(self, video_ids: list[str], sizes=(1, 10, 25, 50, 51)) -> list[dict]:
        rows = []
        for n in sizes:
            batch = video_ids[:n]
            if len(batch) < n:
                rows.append({"requested": n, "skipped": "not enough ids"}); continue
            q0 = self.quota_used
            status, body, dur = self._get("videos", {"part": "id", "id": ",".join(batch)}, "video_metadata")
            got = {i["id"] for i in body.get("items", [])}
            rows.append({"requested": n, "http_status": status, "returned": len(got),
                         "missing": len(set(batch) - got), "duration_s": dur,
                         "quota_units_counted": self.quota_used - q0,
                         "error_reason": ((body.get("error") or {}).get("errors") or [{}])[0].get("reason")})
        return rows

    # ---- comment availability (metadata only) -------------------------------
    def availability(self, video_ids: list[str], batch: int = 50) -> list[dict]:
        rows = []
        for i in range(0, len(video_ids), batch):
            chunk = video_ids[i:i + batch]
            status, body, _ = self._get("videos", {"part": "status,statistics,contentDetails",
                                                   "id": ",".join(chunk)}, "statistics")
            found = {it["id"]: it for it in body.get("items", [])}
            for vid in chunk:
                it = found.get(vid)
                rows.append(classify_availability(vid, it, status))
        return rows


def classify_availability(video_id: str, item: Optional[dict], http_status: Optional[int]) -> dict:
    """Return status only; never comment content.
    available      : commentCount reported
    disabled_mfk   : no commentCount and status.madeForKids is true
    disabled_other : no commentCount and madeForKids is false
    unknown        : no commentCount and madeForKids missing
    unavailable    : video not returned (private, deleted or region-blocked)
    api_error      : request failed
    """
    if http_status != 200:
        return {"video_id": video_id, "comment_status": "api_error"}
    if item is None:
        return {"video_id": video_id, "comment_status": "unavailable"}
    stats, st = item.get("statistics") or {}, item.get("status") or {}
    mfk = st.get("madeForKids")
    dur = (item.get("contentDetails") or {}).get("duration")
    if "commentCount" in stats:
        s = "available"
    elif mfk is True:
        s = "disabled_mfk"
    elif mfk is False:
        s = "disabled_other"
    else:
        s = "unknown"
    return {"video_id": video_id, "comment_status": s, "made_for_kids": mfk, "duration_iso": dur}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["channels", "batch-test", "catalogue", "availability"])
    ap.add_argument("--data", type=Path, default=ROOT / "data")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key:
        print("Set YOUTUBE_API_KEY first (see .env.example).", file=sys.stderr)
        return 2
    p = YouTubeProbe(key, a.data)
    priv = a.data / "private" / "youtube_probe"  # git-ignored; expires with Bronze
    priv.mkdir(parents=True, exist_ok=True)
    if a.cmd == "channels":
        out = p.channels()
    else:
        chans = json.loads((priv / "channels.json").read_text())
        main_ch = next(c for c in chans if c.get("found"))
        ids, pages = p.list_uploads(main_ch["uploads_playlist"], limit=a.limit if a.cmd != "catalogue" else None)
        if a.cmd == "batch-test":
            out = p.batch_test(ids)
        elif a.cmd == "catalogue":
            out = {"channel": main_ch["title"], "listed_ids": len(ids), "unique_ids": len(set(ids)),
                   "duplicates": len(ids) - len(set(ids)), "pages": pages,
                   "channel_reported_count": main_ch["public_video_count"]}
        else:
            out = p.availability(ids[: a.limit] if a.limit else ids)
    (priv / f"{a.cmd}.json").write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps({"cmd": a.cmd, "quota_units_counted": p.quota_used, "run_id": p.run_id}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
