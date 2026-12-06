"""Draw the three Phase 2 report figures from phase2_values.csv (values printed by
scripts/phase2_measures.py on 2026-12-06). Run from anywhere: python make_figures.py"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
d = pd.read_csv(HERE / "phase2_values.csv")
NV, V = "#793C35", "#8C8C8C"
plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "xtick.labelsize": 7,
                     "ytick.labelsize": 7, "legend.fontsize": 8, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.bbox": "tight", "pdf.fonttype": 42})

# Figure 1
fig, ax = plt.subplots(figsize=(6.3, 3.9))
ax.axvline(1, color="#BBBBBB", lw=0.8, zorder=0)
for grp, c, m in [("non-verbal", NV, "o"), ("verbal", V, "s")]:
    s = d[d.dialogue == grp]
    ax.scatter(s.en_x, s.n_eff, s=36, color=c, marker=m, label=f"{grp} (n = {len(s)})", zorder=3, edgecolor="white", lw=0.5)
off = {"Pat & Mat": (6, -2), "Shaun the Sheep": (6, -4), "Mr. Bean": (6, 3), "Pingu": (6, 2), "Timmy Time": (5, 8),
       "'Allo 'Allo!": (-6, 4), "Little Britain": (-6, -6), "Blackadder": (6, 0), "The Office": (6, 3), "Fawlty Towers": (6, -1),
       "Yes Minister": (-6, -5), "Red Dwarf": (6, 0), "The Thin Blue Line": (6, -4), "Not the Nine O'Clock News": (-6, 0)}
for _, r in d.iterrows():
    dx, dy = off[r.series]
    ax.annotate(r.series, (r.en_x, r.n_eff), xytext=(dx, dy), textcoords="offset points", fontsize=7,
                ha="left" if dx > 0 else "right", va="center", color="#333333")
ax.set_xlabel("English over-representation (1 = in line with English Wikipedia's size)")
ax.set_ylabel("Effective number of editions")
ax.set_title("Non-verbal series draw less on English and spread wider", loc="left")
ax.set_xlim(0.2, 1.8); ax.set_ylim(0.5, 11.8)
ax.legend(loc="upper right", frameon=False)
fig.savefig(HERE / "fig_concentration.pdf")

# Figure 2
s = d.sort_values("trend_rel_24").reset_index(drop=True)
fig, ax = plt.subplots(figsize=(6.3, 4.0))
ax.axvline(0, color="#BBBBBB", lw=0.8, zorder=0)
for i, r in s.iterrows():
    c = NV if r.dialogue == "non-verbal" else V
    ax.plot([r.trend_rel, r.trend_rel_24], [i, i], color=c, lw=1, alpha=0.6)
    ax.scatter(r.trend_rel_24, i, color=c, s=30, zorder=3)
    ax.scatter(r.trend_rel, i, facecolor="white", edgecolor=c, s=30, zorder=3, lw=1)
ax.set_yticks(np.arange(len(s))); ax.set_yticklabels(s.series)
for t, dlg in zip(ax.get_yticklabels(), s.dialogue):
    t.set_color(NV if dlg == "non-verbal" else "#333333")
ax.set_xlabel("Trend relative to the platform (% per year)")
ax.set_title("Relative trends: growth for most non-verbal series, decline for Mr. Bean", loc="left")
ax.legend(handles=[Line2D([], [], marker="o", ls="", color="#555555", label="2016–2024"),
                   Line2D([], [], marker="o", ls="", mfc="white", mec="#555555", label="2016–2025")],
          loc="lower right", frameon=False)
fig.savefig(HERE / "fig_trends.pdf")

# Figure 3
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.3, 2.9))
for grp, c, m in [("non-verbal", NV, "o"), ("verbal", V, "s")]:
    t = d[d.dialogue == grp]
    a1.scatter(t.first_year, t.trend_rel_24, color=c, marker=m, s=26, edgecolor="white", lw=0.5, label=grp)
    a2.scatter(t.eds, t.n_eff, color=c, marker=m, s=26, edgecolor="white", lw=0.5)
a1.axhline(0, color="#BBBBBB", lw=0.8, zorder=0)
a1.set_xlabel("First broadcast year"); a1.set_ylabel("Relative trend, 2016–2024 (%/yr)")
a1.set_title("No age gradient", loc="left")
a2.set_xlabel("Editions with an article"); a2.set_ylabel("Effective number of editions")
a2.set_title("Wider coverage, wider spread", loc="left")
for a, letter in ((a1, "a"), (a2, "b")):
    a.margins(0.06)
    a.text(-0.18, 1.02, letter, transform=a.transAxes, fontweight="bold", fontsize=10, va="bottom")
a1.annotate("Pat & Mat", (1982, 12.2), xytext=(6, -2), textcoords="offset points", fontsize=7, va="center")
a1.annotate("Mr. Bean", (1990, -2.7), xytext=(6, 0), textcoords="offset points", fontsize=7, va="center")
a2.annotate("Mr. Bean", (71, 10.6), xytext=(-6, -6), textcoords="offset points", fontsize=7, ha="right", va="center")
a2.annotate("Pat & Mat", (26, 9.2), xytext=(-6, 4), textcoords="offset points", fontsize=7, ha="right", va="center")
a1.legend(loc="upper right", frameon=False, fontsize=7)
fig.tight_layout(w_pad=2.5)
fig.savefig(HERE / "fig_age_coverage.pdf")
print("figures written to", HERE)
