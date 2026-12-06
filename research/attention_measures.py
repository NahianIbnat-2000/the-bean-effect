"""Reference implementation of the Phase 2 attention measures (step 3).

The production values are computed in dbt (models/gold/gold_concentration_yearly.sql,
gold_persistence.sql). This module holds the same formulas in plain Python so that
tests can check the SQL against an independent implementation.

Concentration across editions, for shares s_e = v_e / sum(v) over editions with v_e > 0:
  entropy        H     = -sum s_e ln s_e
  effective n    N_H   = exp(H)              (Hill number of order 1)
  HHI                  = sum s_e^2
  effective n    N_2   = 1 / HHI             (Hill number of order 2)
  evenness       J     = H / ln n            (n = editions with views; undefined for n < 2)

Persistence of monthly attention x_t = ln(total views in month t):
  trend    x_t = a + b t + e_t                 annual growth = exp(12 b) - 1
  rho      e_t = rho e_{t-1} + u_t (OLS slope with intercept, as DuckDB regr_slope)
  seasonal versions add month-of-year dummies to the trend regression
  half-life (months) = ln 0.5 / ln rho_seasonal  for 0 < rho < 1
"""
from __future__ import annotations

import math


def shares(views: list[float]) -> list[float]:
    v = [x for x in views if x > 0]
    tot = sum(v)
    return [x / tot for x in v] if tot > 0 else []


def entropy(views: list[float]) -> float:
    return -sum(s * math.log(s) for s in shares(views))


def hhi(views: list[float]) -> float:
    return sum(s * s for s in shares(views))


def concentration(views: list[float]) -> dict:
    s = shares(views)
    h = entropy(views)
    n = len(s)
    return {"n_editions": n, "entropy": h, "n_eff_entropy": math.exp(h), "hhi": hhi(views),
            "n_eff_hhi": 1 / hhi(views), "evenness": h / math.log(n) if n > 1 else None,
            "share_top": max(s)}


def ols_slope(y: list[float], x: list[float]) -> float:
    n = len(y)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx


def _demean_by(values: list[float], groups: list[int]) -> list[float]:
    sums, counts = {}, {}
    for v, g in zip(values, groups):
        sums[g] = sums.get(g, 0.0) + v
        counts[g] = counts.get(g, 0) + 1
    return [v - sums[g] / counts[g] for v, g in zip(values, groups)]


def persistence(monthly_views: list[float], first_month: int = 1) -> dict:
    """monthly_views: consecutive months, all > 0; first_month = calendar month (1-12) of the first value.

    Seasonal versions add month-of-year dummies, computed by Frisch-Waugh-Lovell:
    demean x and t within calendar month, then regress (exactly equal to OLS with dummies)."""
    x = [math.log(v) for v in monthly_views]
    t = list(range(len(x)))
    moy = [(first_month - 1 + i) % 12 for i in t]
    b = ols_slope(x, t)
    a = sum(x) / len(x) - b * sum(t) / len(t)
    e = [xi - (a + b * ti) for xi, ti in zip(x, t)]
    rho = ols_slope(e[1:], e[:-1])
    xd, td = _demean_by(x, moy), _demean_by([float(v) for v in t], moy)
    bs = sum(p * q for p, q in zip(xd, td)) / sum(q * q for q in td)
    es = [p - bs * q for p, q in zip(xd, td)]
    rho_s = ols_slope(es[1:], es[:-1])
    hl = math.log(0.5) / math.log(rho_s) if 0 < rho_s < 1 else None
    return {"trend_growth_per_year": math.exp(12 * b) - 1, "rho_detrended": rho,
            "trend_growth_seasonal": math.exp(12 * bs) - 1, "rho_seasonal": rho_s, "half_life_months": hl}


def intensity(views: dict[str, float], edition_totals: dict[str, float]) -> dict:
    """r_e = v_e / T_e; effective number of editions of the r shares, and English over-representation
    (r_en divided by the series' overall views / overall edition totals)."""
    r = {e: v / edition_totals[e] for e, v in views.items() if v > 0 and edition_totals.get(e, 0) > 0}
    tot = sum(r.values())
    h = -sum((x / tot) * math.log(x / tot) for x in r.values())
    overall = sum(views[e] for e in r) / sum(edition_totals[e] for e in r)
    return {"n_eff_intensity": math.exp(h),
            "en_overrep": r["en.wikipedia"] / overall if "en.wikipedia" in r else None}
