"""Phase 2, step 3: print and save the attention measures, and cross-check them.

    python -m scripts.phase2_measures

Reads the Gold measure tables built by transform_dag, recomputes every
concentration and persistence value in plain Python (research/attention_measures.py)
from gold_entity_attention_total_monthly, and stops if the two disagree.
Writes research/results/phase2_{concentration_yearly,persistence,cell_measures}.csv.
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")
from pipelines.tasks import WAREHOUSE, connect_with_retry  # noqa: E402
from research.attention_measures import concentration, intensity, persistence  # noqa: E402

OUT = ROOT / "research" / "results"
TOL = 1e-9


def fetch(con, sql):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def save(rows, name):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def f(x, d=2):
    return "" if x is None else f"{x:,.{d}f}"


def main() -> int:
    con = connect_with_retry(WAREHOUSE, read_only=True)
    conc = fetch(con, "select * exclude (views_total) , views_total from gold.gold_concentration_yearly order by cell, series_title, year")
    pers = fetch(con, "select * from gold.gold_persistence order by cell, series_title")
    cells = fetch(con, "select * from gold.gold_cell_measures order by cell")
    y0, y1 = min(r["year"] for r in conc), max(r["year"] for r in conc)
    raw = con.execute(f"""select qid, project, period_start, views_total from gold.gold_entity_attention_total_monthly
                          where year(period_start) between {y0} and {y1}""").fetchall()
    tot = con.execute(f"""select project, period_start, edition_views from silver.silver_edition_totals_monthly
                          where year(period_start) between {y0} and {y1}""").fetchall()
    con.close()

    # Independent recomputation of every stored value
    ey, mon = defaultdict(lambda: defaultdict(int)), defaultdict(lambda: defaultdict(int))
    em = defaultdict(lambda: defaultdict(int))  # (qid, project) -> month -> views
    for q, p, d, v in raw:
        ey[(q, d.year)][p] += v
        mon[q][d] += v
        em[(q, p)][d] += v
    T_month = {(p, d): v for p, d, v in tot}
    T_year = defaultdict(int)
    T_months = defaultdict(int)
    for p, d, v in tot:
        T_year[(p, d.year)] += v
        if v > 0:
            T_months[p] += 1
    complete = {p for p, n in T_months.items() if n == (y1 - y0 + 1) * 12}
    missing_totals = sorted({p for (_, p) in em} - complete)
    worst, checked, bad = 0.0, 0, []
    label = [""]

    def cmp(a, b, what=""):
        nonlocal worst, checked
        if a is None or b is None:
            if (a is None) != (b is None):
                worst = max(worst, 1.0)
                bad.append((1.0, label[0], what, a, b))
            return
        checked += 1
        d = abs(a - b) / max(1.0, abs(b))
        worst = max(worst, d)
        if d >= TOL:
            bad.append((d, label[0], what, a, b))

    for r in conc:
        label[0] = f"{r['series_title']} {r['year']}"
        ref = concentration(list(ey[(r["qid"], r["year"])].values()))
        for k in ("entropy", "hhi", "n_eff_entropy", "n_eff_hhi"):
            cmp(r[k], ref[k], k)
        if T_year:
            yt = {p: T_year[(p, r["year"])] for p in ey[(r["qid"], r["year"])]}
            ri = intensity(dict(ey[(r["qid"], r["year"])]), yt)
            cmp(r["n_eff_intensity"], ri["n_eff_intensity"], "n_eff_intensity")
            cmp(r["en_overrep"], ri["en_overrep"], "en_overrep")
    for r in pers:
        label[0] = r["series_title"]
        months = sorted(m for m, v in mon[r["qid"]].items() if v > 0)
        ref = persistence([mon[r["qid"]][m] for m in months], months[0].month)
        cmp(r["trend_growth_per_year"], ref["trend_growth_per_year"], "trend_growth_per_year")
        cmp(r["rho_detrended"], ref["rho_detrended"], "rho_detrended")
        cmp(r["rho_seasonal"], ref["rho_seasonal"], "rho_seasonal")
        m24 = [m for m in months if m.year <= 2024]
        cmp(r["trend_growth_2016_2024"], persistence([mon[r["qid"]][m] for m in m24], m24[0].month)["trend_growth_per_year"], "trend_2016_2024")
        if T_month:
            basket = [p for (q, p), d in em.items() if q == r["qid"] and p in complete
                      and len({m.year for m, v in d.items() if v > 0}) == y1 - y0 + 1]
            rel = []
            for m in months:
                v = sum(em[(r["qid"], p)].get(m, 0) for p in basket)
                t = sum(T_month.get((p, m), 0) for p in basket)
                if v > 0 and t > 0:
                    rel.append((m, 1e6 * v / t))
            pr = persistence([x for _, x in rel], rel[0][0].month)
            cmp(r["trend_relative"], pr["trend_growth_per_year"], "trend_relative")
            cmp(r["rho_relative_seasonal"], pr["rho_seasonal"], "rho_relative_seasonal")
    print(f"Cross-check SQL vs Python reference: {checked} values, largest relative difference {worst:.2e} "
          f"({'OK' if worst < TOL else 'MISMATCH'})")
    if T_month and missing_totals:
        print(f"NOTE: {len(missing_totals)} editions lack a platform total for some month and are left out of the "
              f"relative measures: {', '.join(missing_totals[:15])}")
    if not T_month:
        print("NOTE: no edition totals yet; relative measures were not checked (run wikimedia_ingestion_dag).")
    if worst >= TOL:
        print(f"{len(bad)} values differ. Largest:")
        for d, lab, what, a, b in sorted(bad, key=lambda x: (x[0] is None, x[0]), reverse=True)[:15]:
            print(f"   {d:.2e}  {lab:<40} {what:<24} sql={a}  python={b}")
        return 1

    save(conc, "phase2_concentration_yearly.csv")
    save(pers, "phase2_persistence.csv")
    save(cells, "phase2_cell_measures.csv")

    print(f"\nWindow {y0}-{y1}. Concentration: N_eff = exp(entropy) (effective number of editions); "
          f"'fixed' = editions with views in every year.")
    by = defaultdict(dict)
    for r in conc:
        by[r["qid"]][r["year"]] = r
    print(f"{'cell':<13}{'series':<34}{'eds':>5}{'N_eff':>7}{'N_int':>7}{'en_x':>6}{'HHI':>7}{'en%':>6}{'top':>15}"
          f"{'N_eff ' + str(y0):>11}{str(y1):>7}{'fixed ' + str(y0):>11}{str(y1):>7}")
    for p in pers:
        ys = by[p["qid"]]
        avg = lambda k: sum(ys[y][k] for y in ys) / len(ys)  # noqa: E731
        a, b = ys.get(y0, {}), ys.get(y1, {})
        avgn = lambda k: (lambda v: sum(v) / len(v) if v else None)(  # noqa: E731
            [ys[y][k] for y in ys if ys[y][k] is not None])
        print(f"{p['cell']:<13}{p['series_title'][:33]:<34}{avg('n_editions'):>5.0f}{avg('n_eff_entropy'):>7.1f}"
              f"{f(avgn('n_eff_intensity'), 1):>7}{f(avgn('en_overrep')):>6}"
              f"{avg('hhi'):>7.3f}{100 * avg('share_en'):>6.0f}{(b.get('top_edition') or '')[:14]:>15}"
              f"{f(a.get('n_eff_entropy'), 1):>11}{f(b.get('n_eff_entropy'), 1):>7}"
              f"{f(a.get('n_eff_entropy_fixed'), 1):>11}{f(b.get('n_eff_entropy_fixed'), 1):>7}")

    print("\nPersistence, monthly. abs = all editions summed; rel = views per million edition pageviews on the "
          "fixed basket (relative to the platform). Trends are growth per year. rho = AR(1) after trend and "
          "month-of-year effects; half-life in months.")
    print(f"{'cell':<13}{'series':<34}{'abs':>7}{'abs-24':>8}{'rel':>7}{'rel-24':>8}{'rho':>6}{'h-life':>7}"
          f"{'25/16':>7}{'24/16':>7}{'sh.corr':>8}")
    pct = lambda x: "" if x is None else f"{100 * x:.1f}%"  # noqa: E731
    for p in pers:
        print(f"{p['cell']:<13}{p['series_title'][:33]:<34}{pct(p['trend_growth_per_year']):>7}"
              f"{pct(p['trend_growth_2016_2024']):>8}{pct(p['trend_relative']):>7}{pct(p['trend_relative_2016_2024']):>8}"
              f"{f(p['rho_seasonal']):>6}{f(p['half_life_months'], 1):>7}{f(p['ratio_last_first_year']):>7}"
              f"{f(p['ratio_2024_first_year']):>7}{f(p['share_corr_first_last']):>8}")

    print("\nCell means (descriptive; cells hold 1 to 6 series). N_int = effective editions of intensity "
          "(views / edition total); en_x = English over-representation (1 = in line with edition size).")
    print(f"{'cell':<13}{'n':>3}{'eds':>5}{'N_eff':>7}{'N_int':>7}{'en%':>5}{'en_x':>6}{'dN_fix':>7}"
          f"{'abs':>7}{'rel':>7}{'rel-24':>8}{'rho':>6}")
    for c in cells:
        print(f"{c['cell']:<13}{c['n_series']:>3}{c['mean_editions']:>5.0f}{c['mean_n_eff_entropy']:>7.1f}"
              f"{f(c['mean_n_eff_intensity'], 1):>7}{100 * c['mean_share_en']:>5.0f}{f(c['mean_en_overrep']):>6}"
              f"{f(c['mean_change_n_eff_fixed'], 1):>7}{pct(c['mean_trend_growth']):>7}"
              f"{pct(c['mean_trend_relative']):>7}{pct(c['mean_trend_relative_2016_2024']):>8}"
              f"{f(c['mean_rho_seasonal']):>6}")
    print(f"\nSaved to {OUT.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
