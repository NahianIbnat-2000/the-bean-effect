"""Generate numbers.tex and figures for the Phase 1 report from real artefacts.
Every number in the report that comes from the pilot is a macro defined here."""
import json
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["font.family"] = "DejaVu Sans"
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
m = json.loads((ROOT / "data" / "pilot" / "measurements.json").read_text())
tests = json.loads((OUT / "test_results.json").read_text())

R, S, P, Z = m["requests"], m["storage"], m["panel"], m["sizing"]
nums = {
    "pvAttempts": R["attempts"], "pvLogical": R["logical_requests"], "pvOk": R["logical_requests_ok"],
    "pvFailed": R["logical_requests_failed"], "pvTooMany": R["status_counts"].get("429", 0),
    "pvTooManyShare": f'{100 * R["http_429_share_of_attempts"]:.1f}',
    "pvFirstTooManyShare": f'{100 * R["first_attempt_429_share"]:.1f}',
    "pvMedianReq": f'{R["median_request_s"]:.2f}', "pvElapsed": R["elapsed_min"],
    "pvSecPerReq": R["effective_s_per_logical_request"],
    "bzFiles": S["bronze_payload_files"], "bzKB": f'{S["bronze_bytes"] / 1024:.0f}',
    "stgKB": f'{S["staging_parquet_bytes"] / 1024:.0f}',
    "panelRows": f'{P["monthly_rows"]:,}', "panelArticles": P["articles"], "panelEditions": P["language_editions"],
    "panelMonths": P["months_in_window"], "enArticles": P["en_articles"],
    "enCoverage": f'{100 * P["en_mean_coverage"]:.1f}', "enFull": P["en_articles_full_coverage"],
    "nonEnArticles": P["non_en_articles"],
    "nonEnCoverage": f'{100 * P["non_en_mean_coverage"]:.1f}' if P["non_en_mean_coverage"] is not None else "n/a",
    "dailyFirst": P["daily_first_day"], "zeroMonths": P["zero_view_months"],
    "llBean": Z["editions_with_article_for_anchors"].get("Mr. Bean", 0),
    "llBlack": Z["editions_with_article_for_anchors"].get("Blackadder", 0),
    "llShaun": Z["editions_with_article_for_anchors"].get("Shaun the Sheep", 0),
    "anchorMaxRows": f'{Z["theoretical_max_monthly_rows_anchors"]:,}',
    "anchorHours": Z["projected_hours_for_anchor_panel_at_measured_rate"],
    "rowsPerReq": Z["measured_rows_per_ok_request_monthly"],
    "redirects": sum(s["redirected"] for s in m["summaries"]), "summaries": len(m["summaries"]),
    "testsPassed": tests["pytest_passed"], "testsFailed": tests["pytest_failed"],
    "dbtPass": tests["dbt_pass"], "dbtErr": tests["dbt_error"],
    "cutoff": R["last_attempt_at"][:16].replace("T", " "),
}
runs = [json.loads(l) for l in (ROOT / "data" / "ops" / "runs.jsonl").read_text().splitlines()]
inc = [r for r in runs if r["task_id"] == "fetch_pageviews_incremental" and "manual__" in r["run_id"]]
nums.update({"incOneHttp": inc[0]["http_requests"], "incOneRetries": inc[0]["http_retries"],
             "incOneRows": inc[0]["records_out"], "incTwoHttp": inc[1]["http_requests"],
             "incTwoRows": inc[1]["records_out"],
             "incThreeHttp": inc[2]["http_requests"] if len(inc) > 2 else "n/a",
             "incThreeRows": inc[2]["records_out"] if len(inc) > 2 else "n/a",
             "dagRuns": len({r["run_id"] for r in runs if r["status"] == "success" and "manual__" in r["run_id"]})})
rc = json.loads((ROOT / "data" / "pilot" / "redirect_check.json").read_text())
nums.update({"rdOldViews": f'{rc["Mr._Bean_(animated_TV_series)"]["views"]:,}',
             "rdNewViews": f'{rc["Mr._Bean:_The_Animated_Series"]["views"]:,}',
             "rdOldMonths": rc["Mr._Bean_(animated_TV_series)"]["months"],
             "rdNewMonths": rc["Mr._Bean:_The_Animated_Series"]["months"]})
idem = json.loads((ROOT / "data" / "pilot" / "idempotency.json").read_text())
nums.update({"idemSame": "identical" if idem["identical"] else "NOT identical",
             "silverRows": f'{idem["run2"]["silver.silver_pageviews_monthly"]:,}'})
lines = [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in nums.items()]
(OUT / "numbers.tex").write_text("\n".join(lines) + "\n")

# Figure 1: months observed per English seed article
en = sorted([r for r in P["per_article"] if r["project"] == "en.wikipedia"], key=lambda r: r["months_observed"])
fig, ax = plt.subplots(figsize=(6.6, 4.4))
labels = [r["article"].replace("_", " ") for r in en]
vals = [r["months_observed"] for r in en]
cols = ["#793C35" if v < P["months_in_window"] else "#795B40" for v in vals]
ax.barh(labels, vals, color=cols)
ax.axvline(P["months_in_window"], color="#292724", lw=0.8, ls="--")
ax.set_xlabel(f'Months with data (window: {P["months_in_window"]} months, Jul 2015 to Nov 2026)')
ax.tick_params(axis="y", labelsize=7.5)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(OUT / "fig_coverage.pdf")

# Figure 2: attempt outcomes over time
audit = [json.loads(l) for p in sorted((ROOT / "data" / "pilot").glob("audit_*.jsonl")) for l in p.read_text().splitlines()]
from datetime import datetime
t0 = datetime.fromisoformat(audit[0]["started_at"])
xs = [(datetime.fromisoformat(a["started_at"]) - t0).total_seconds() / 60 for a in audit]
fig, ax = plt.subplots(figsize=(6.6, 2.2))
ok = [(x) for x, a in zip(xs, audit) if a["status"] == 200]
tm = [(x) for x, a in zip(xs, audit) if a["status"] == 429]
ax.scatter(ok, [1] * len(ok), marker="|", s=120, color="#795B40", label="200 OK")
ax.scatter(tm, [0] * len(tm), marker="x", s=25, color="#793C35", label="429 Too Many Requests")
ax.set_yticks([0, 1], ["429", "200"])
ax.set_xlabel("Minutes since first request")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.35), ncol=2, frameon=False, fontsize=8)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(OUT / "fig_requests.pdf")
print("ok", len(nums))
