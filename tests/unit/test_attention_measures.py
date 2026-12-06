"""Attention measures on hand-checkable SYNTHETIC numbers."""
import math

import pytest

from research.attention_measures import concentration, persistence


def test_equal_shares_give_n_eff_equal_to_n():
    c = concentration([10, 10, 10, 10])
    assert c["n_eff_entropy"] == pytest.approx(4) and c["n_eff_hhi"] == pytest.approx(4)
    assert c["hhi"] == pytest.approx(0.25) and c["evenness"] == pytest.approx(1)


def test_one_edition_is_full_concentration_and_zero_views_are_ignored():
    c = concentration([50, 0, 0])
    assert c["n_editions"] == 1 and c["hhi"] == 1 and c["n_eff_entropy"] == 1 and c["evenness"] is None


def test_uneven_shares():
    c = concentration([75, 25])
    h = -(0.75 * math.log(0.75) + 0.25 * math.log(0.25))
    assert c["entropy"] == pytest.approx(h) and c["hhi"] == pytest.approx(0.625)
    assert 1 < c["n_eff_hhi"] < c["n_eff_entropy"] < 2  # Hill numbers fall with order


def test_persistence_recovers_trend_and_ar1():
    # AR(1) residuals (rho 0.8, seeded) around a 10% yearly decline
    import random
    rng = random.Random(1)
    b = math.log(0.9) / 12
    e, xs = 0.0, []
    for t in range(240):
        e = 0.8 * e + rng.gauss(0, 0.2)
        xs.append(math.exp(8 + b * t + e))
    p = persistence(xs)
    assert p["trend_growth_per_year"] == pytest.approx(-0.10, abs=0.02)
    assert 0.7 < p["rho_detrended"] < 0.9 and p["half_life_months"] > 1


def test_seasonal_trend_equals_ols_with_month_dummies():
    np = pytest.importorskip("numpy")
    import random
    rng = random.Random(4)
    xs = [math.exp(5 + 0.004 * t + 0.6 * math.sin(t * math.pi / 6) + rng.gauss(0, 0.1)) for t in range(60)]
    p = persistence(xs, first_month=3)
    t = np.arange(60.0)
    moy = (2 + np.arange(60)) % 12
    X = np.column_stack([t] + [(moy == m).astype(float) for m in range(12)])
    beta = np.linalg.lstsq(X, np.log(xs), rcond=None)[0]
    assert p["trend_growth_seasonal"] == pytest.approx(math.exp(12 * beta[0]) - 1, rel=1e-9)


def test_seasonality_no_longer_inflates_or_hides_persistence():
    import random
    rng = random.Random(2)
    e, xs = 0.0, []
    for t in range(240):
        e = 0.5 * e + rng.gauss(0, 0.1)
        xs.append(math.exp(8 + 0.8 * math.cos(t * math.pi / 6) + e))  # strong yearly cycle
    p = persistence(xs)
    assert abs(p["rho_seasonal"] - 0.5) < 0.1 < abs(p["rho_detrended"] - 0.5)


def test_intensity_corrects_for_edition_size():
    from research.attention_measures import intensity
    # the series takes the same 0.1% of every edition's traffic: even relative to size
    v = {"en.wikipedia": 1000, "de.wikipedia": 100, "fr.wikipedia": 50}
    T = {"en.wikipedia": 1e6, "de.wikipedia": 1e5, "fr.wikipedia": 5e4}
    r = intensity(v, T)
    assert r["n_eff_intensity"] == pytest.approx(3) and r["en_overrep"] == pytest.approx(1)
    assert concentration(list(v.values()))["n_eff_entropy"] < 2  # raw shares look concentrated


def test_parse_aggregate_payload():
    import json
    from datetime import date
    from ingestion.wikimedia.connector import aggregate_url, parse_aggregate
    body = json.dumps({"items": [{"project": "en.wikipedia", "access": "all-access", "agent": "user",
                                  "granularity": "monthly", "timestamp": "2016010100", "views": 123}]}).encode()
    assert parse_aggregate(body) == [{"project": "en.wikipedia", "period_start": date(2016, 1, 1), "access": "all-access",
                                      "agent": "user", "granularity": "monthly", "views": 123}]
    assert aggregate_url("en.wikipedia", date(2015, 1, 1), date(2026, 11, 28)).endswith(
        "/aggregate/en.wikipedia/all-access/user/monthly/20150701/20261128")
