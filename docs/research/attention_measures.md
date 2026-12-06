# Attention measures (Phase 2, step 3)

All measures use `gold_entity_attention_total_monthly` (article views + included redirect views, after title-history amendment 1) and complete calendar years only: **2016–2025** (`measure_start_year`, `measure_end_year` in `dbt/dbt_project.yml`). 2015 starts in July and 2026 is incomplete, so both are left out to keep years comparable.

## Concentration across language editions (OD-RQ2) — `gold.gold_concentration_yearly`

For series *i* in year *t*, with views *v* in edition *e* and share *s = v_e / Σ v* over editions with views > 0:

| Measure | Formula | Reading |
|---|---|---|
| Entropy | H = −Σ s ln s | 0 when one edition holds all attention |
| Effective number of editions | N_H = exp(H) | as if attention were split equally across N_H editions |
| HHI | Σ s² | 1 = one edition; 1/n = equal split |
| Effective number (order 2) | N_2 = 1/HHI | weights large editions more than N_H; N_2 ≤ N_H |
| Evenness | J = H / ln n | 1 = equal split over the n editions with views |
| English share | s_en | |

These are the Hill numbers of order 1 and 2 used for diversity (Hill, 1973; Jost, 2006) and the Herfindahl–Hirschman index used for market concentration.

**Fixed basket.** The number of editions with an article grows over time, and a new edition raises N_H even when attention is unchanged (shown on synthetic data: +0.95 editions from one new article, −0.04 on the fixed basket). Each measure is therefore also computed on the editions that have views in *every* year of the window (`n_eff_entropy_fixed`, `hhi_fixed`). Changes over time are read from the fixed basket; levels from both.

**Coverage.** Series with articles in more editions can reach a higher N_H. `n_editions` is reported next to every value (OD-RQ5).

**Relative to edition size (intensity).** Raw shares favour large editions: English Wikipedia alone serves a large part of all pageviews, so a high English share can simply mean English is big. For each edition, intensity r_e = v_e / T_e, where T_e is the edition's total user pageviews in the year (the Wikimedia `pageviews/aggregate` endpoint). `n_eff_intensity` is the effective number of editions computed on the shares of r: it equals n when the series takes the same fraction of every edition's traffic. `en_overrep` = r_en / (Σv / ΣT): 1 means the series is as present in English as its overall level predicts; 2 means twice as present.

## Persistence over time (OD-RQ3) — `gold.gold_persistence`

Two monthly series per franchise:
- **abs:** x_t = ln(views summed over all editions).
- **rel:** x_t = ln(10⁶ × Σ_e v_e,t / Σ_e T_e,t) over the series' fixed-basket editions that also have a platform total in every month of the window (so the composition of numerator and denominator never changes): views per million pageviews of the editions it is read in. Human pageviews to Wikipedia fell about 8% year on year in 2025 after the Foundation reclassified bot traffic (Wikimedia Foundation, October 2025), so an absolute decline can reflect the platform rather than the series. `rel` removes that common movement.

Measures:
- **Trend:** x_t = a + b t + e_t (OLS). Growth per year = exp(12b) − 1. Reported for 2016–2025 and **2016–2024**, because traffic from March to August 2025 was reclassified after a bot-detection update, which breaks comparability of 2025 with earlier years.
- **Persistence:** ρ = OLS slope of e_t on e_{t−1}, where e is the residual after the trend **and month-of-year dummies** (`rho_seasonal`; dummies via Frisch–Waugh–Lovell demeaning within calendar month, which equals OLS with dummies, checked against a matrix solution in the unit tests). Without the dummies, a yearly cycle (Christmas specials, school holidays) biases ρ; `rho_detrended` (no dummies) is kept for comparison. Half-life = ln 0.5 / ln ρ_seasonal months.
- **Ratio:** views in 2025 / views in 2016, and 2024 / 2016.
- **Share stability:** correlation of edition shares in 2016 and 2025 (an edition missing in one year has share 0).

## Cell summaries — `gold.gold_cell_measures`
Means of series-level values within each cell. Cells hold 1 to 6 series (NV_adult holds one), so these describe the corpus; they are not estimates for a population and carry no standard errors.

## Checks
- SQL values are recomputed in Python (`research/attention_measures.py`) by `scripts/phase2_measures.py`; the script stops if any value differs by more than 1e-9 (relative).
- Unit tests: equal shares give N = n; one edition gives HHI = 1; the trend and ρ of a simulated AR(1) series are recovered.

## Limits
Pageviews are requests, not people; editions are not countries. Bot traffic misclassified as user traffic can create one-month spikes, which affect ρ and small-edition shares; no spike filter is applied yet. All results are descriptive and carry no causal reading.
