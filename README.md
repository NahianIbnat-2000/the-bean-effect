# THE BEAN EFFECT

**Comedy without borders. Data beyond words.**
*Serious Data. Silly Business.*

An open-data-first data engineering platform, demonstrated on Mr. Bean and a documented comparison corpus. Theme: Organised Chaos, British retro meets modern data engineering.

> Independent educational research project. Not affiliated with, endorsed by or connected to Banijay, Tiger Aspect, Rowan Atkinson or any rights holder of the Mr. Bean franchise.

## Status (Phase 1)
See `docs/reports/phase1_implementation_report.pdf`. Track A (open data) is being built; Track B (YouTube research) is blocked by design until permissions exist (`configs/approvals.yaml`).

## Layout
| Path | What |
|---|---|
| `configs/policy_registry.yaml` | Machine-readable source policies (Compliance Engine) |
| `compliance/` | Decision layer (default deny), lineage, lifecycle deletion, export guard |
| `ingestion/` | Connectors: Wikimedia, Wikipedia REST, Wikidata, TVmaze; YouTube probe (Track B) |
| `transformations/`, `dbt/` | Bronze → staging (Python) → Silver/Gold (dbt-duckdb) |
| `pipelines/`, `dags/` | Task functions and Airflow DAGs |
| `entity_resolution/` | Matcher, evaluation, canonical registries |
| `research/hypothesis_registry.yaml` | All research questions with status and history |
| `docs/` | Spec v2, ADRs, risk register, access package, review sheets, reports |

## Setup on Windows (Git Bash)
```bash
# 1. Python env (Python 3.12)
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt -r requirements-dev.txt

# 2. Tests (synthetic fixtures + recorded CC0 responses; no network)
python -m pytest -q tests

# 3. Pilot against real Wikimedia APIs (slow on purpose: 20 s between requests)
python -m scripts.pilot_open_data --interval 20 --skip-existing

# 4. Build staging + dbt (run from the project folder)
mkdir -p data/warehouse
python -c "from pipelines.tasks import task_build_staging; print(task_build_staging())"
dbt build --project-dir dbt --profiles-dir dbt

# 5. Airflow (Docker Desktop with WSL 2 backend running)
cp .env.example .env      # then edit POSTGRES_PASSWORD
docker compose up -d
# UI: http://127.0.0.1:8080  (bound to localhost only)
```

## Track B probe (optional, default YouTube terms)
Set `YOUTUBE_API_KEY` in `.env`, then:
```bash
python -m ingestion.youtube.probe channels
python -m ingestion.youtube.probe batch-test --limit 60
python -m ingestion.youtube.probe catalogue
python -m ingestion.youtube.probe availability --limit 500
```
Outputs go to `data/private/` (git-ignored) and Bronze partitions that expire after 30 days. No comment text is requested.

## Licences and attribution
Pageview data: Wikimedia Foundation, CC0 1.0. Structured data: Wikidata, CC0. Episode data: TVmaze, CC BY-SA. IMDb data is used internally only and never published.
# the-bean-effect
