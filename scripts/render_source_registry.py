"""Render configs/policy_registry.yaml to docs/source_registry/SOURCE_REGISTRY.md."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from compliance.registry import load_registry  # noqa: E402

reg = load_registry()
ops = ["ingest", "retain", "aggregate", "derive_metric", "combine_cross_owner", "public_export", "redistribute"]
lines = [f"# Source registry (generated from policy registry {reg.version})", "",
         "Do not edit by hand: run `python scripts/render_source_registry.py`.", "",
         "| Source | Category | Licence | Status | Retention (days) | " + " | ".join(ops) + " | Last verified | Policy |",
         "|" + "---|" * (8 + len(ops))]
for c in reg.iter_categories():
    cells = [c.source_id, c.data_category, c.licence, c.permission_status, str(c.max_days or "none")]
    cells += [c.operations.get(o, "block*") for o in ops]
    cells += [str(c.last_verified or "not reviewed"), f"[link]({c.policy_url})"]
    lines.append("| " + " | ".join(cells) + " |")
lines += ["", "`block*` = not listed, so blocked by default."]
out = ROOT / "docs" / "source_registry" / "SOURCE_REGISTRY.md"
out.write_text("\n".join(lines) + "\n")
print(out)
