"""Figures 1-4 of the final case study, from committed result files.
Run from the repository root:  python docs/reports/final/make_figures.py"""
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.lines import Line2D

OUT = Path(__file__).resolve().parent
R = OUT.parents[2]
d = pd.read_csv(R / "docs/reports/phase2/phase2_values.csv")
c = pd.read_csv(R / "research/corpus/corpus_v1.csv")
c = c[c.in_corpus.astype(str).str.lower().isin(["true", "1", "yes"])].copy()
c["series"] = c.title.str.replace(r" \(\d{4}\)$", "", regex=True)
d["code"] = d.series.map(dict(zip(c.series, c.dialogue_code)))

NV, G = "#793C35", "#7A7A7A"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                     "font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.bbox": "tight", "pdf.fonttype": 42})
STY = {"nonverbal": (NV, "o", "coded non-verbal (5)"), "verbal": (G, "s", "coded verbal (6)"), "unsure": (G, "^", "coded unsure (3)")}

# Figure 1
fig, ax = plt.subplots(figsize=(6.3, 3.9))
ax.axvline(1, color="#BBBBBB", lw=0.8, zorder=0)
for k, (col, m, lab) in STY.items():
    s = d[d.code == k]
    ax.scatter(s.en_x, s.n_eff, s=36, color=col, marker=m, label=lab, zorder=3, edgecolor="white", lw=0.5)
off = {"Pat & Mat": (6, -2), "Shaun the Sheep": (6, -4), "Mr. Bean": (6, 3), "Pingu": (6, 2), "Timmy Time": (5, 8),
       "'Allo 'Allo!": (-6, 4), "Little Britain": (-6, -6), "Blackadder": (6, 0), "The Office": (6, 3), "Fawlty Towers": (6, -1),
       "Yes Minister": (-6, -5), "Red Dwarf": (6, 0), "The Thin Blue Line": (6, -4), "Not the Nine O'Clock News": (-6, 0)}
for _, r in d.iterrows():
    dx, dy = off[r.series]
    ax.annotate(r.series, (r.en_x, r.n_eff), xytext=(dx, dy), textcoords="offset points", fontsize=7,
                ha="left" if dx > 0 else "right", va="center", color="#333333")
ax.set_xlabel("English over-representation, $X$ (1 = in line with English Wikipedia's size)")
ax.set_ylabel("Effective number of editions, $N$")
ax.set_xlim(0.2, 1.8); ax.set_ylim(0.5, 11.8); ax.legend(loc="upper right", frameon=False)
fig.savefig(OUT / "fig1_concentration.pdf"); plt.close(fig)

# Figure 2
s = d.sort_values("trend_rel_24").reset_index(drop=True)
fig, ax = plt.subplots(figsize=(6.3, 4.0)); ax.axvline(0, color="#BBBBBB", lw=0.8, zorder=0)
for i, r in s.iterrows():
    col, m, _ = STY[r.code]
    ax.plot([r.trend_rel, r.trend_rel_24], [i, i], color=col, lw=1, alpha=0.6)
    ax.scatter(r.trend_rel_24, i, color=col, marker=m, s=30, zorder=3)
    ax.scatter(r.trend_rel, i, facecolor="white", edgecolor=col, marker=m, s=30, zorder=3, lw=1)
ax.set_yticks(np.arange(len(s))); ax.set_yticklabels(s.series)
for t, k in zip(ax.get_yticklabels(), s.code):
    t.set_color(NV if k == "nonverbal" else "#333333")
ax.set_xlabel("Trend relative to platform traffic, $g^{\\mathrm{rel}}$ (% per year)")
ax.legend(handles=[Line2D([], [], marker="o", ls="", color="#555555", label="2016–2024 (filled)"),
                   Line2D([], [], marker="o", ls="", mfc="white", mec="#555555", label="2016–2025 (open)"),
                   Line2D([], [], marker="o", ls="", color=NV, label="non-verbal"),
                   Line2D([], [], marker="s", ls="", color=G, label="verbal"),
                   Line2D([], [], marker="^", ls="", color=G, label="unsure")], loc="lower right", frameon=False)
fig.savefig(OUT / "fig2_trends.pdf"); plt.close(fig)

# Figure 3
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.3, 2.9))
for k, (col, m, lab) in STY.items():
    t = d[d.code == k]
    a1.scatter(t.first_year, t.trend_rel_24, color=col, marker=m, s=26, edgecolor="white", lw=0.5,
               label=lab.split(" (")[0].replace("coded ", ""))
    a2.scatter(t.eds, t.n_eff, color=col, marker=m, s=26, edgecolor="white", lw=0.5)
a1.axhline(0, color="#BBBBBB", lw=0.8, zorder=0)
a1.set_xlabel("First broadcast year"); a1.set_ylabel("Relative trend 2016–2024 (%/yr)")
a2.set_xlabel("Editions with views (mean per year)"); a2.set_ylabel("Effective number of editions")
for a, l in ((a1, "a"), (a2, "b")):
    a.margins(0.06); a.text(-0.2, 1.02, l, transform=a.transAxes, fontweight="bold", fontsize=10, va="bottom")
a1.annotate("Pat & Mat", (1982, 12.2), xytext=(6, -2), textcoords="offset points", fontsize=7, va="center")
a1.annotate("Mr. Bean", (1990, -2.7), xytext=(6, 0), textcoords="offset points", fontsize=7, va="center")
a2.annotate("Mr. Bean", (71, 10.6), xytext=(-6, -6), textcoords="offset points", fontsize=7, ha="right", va="center")
a2.annotate("Pat & Mat", (26, 9.2), xytext=(-6, 4), textcoords="offset points", fontsize=7, ha="right", va="center")
a1.legend(loc="upper right", frameon=False, fontsize=7); fig.tight_layout(w_pad=2.5)
fig.savefig(OUT / "fig3_age_coverage.pdf"); plt.close(fig)

# Figure 4
dd = pd.read_csv(R / "research/results/spike_check_daily.csv", parse_dates=["day"])
lb = pd.read_csv(R / "research/results/spike_check_daily_LittleBritain2003202007.csv", parse_dates=["day"])
u = lambda df: df[(df.agent == "user") & (df.access == "all-access")]
norm = lambda x, m: x.views / x[x.day.dt.strftime("%Y-%m") == m].views.median()
fig, axs = plt.subplots(1, 3, figsize=(6.6, 2.6), sharey=True)
mb = u(dd[dd.series.str.startswith("Mr. Bean")])
for proj, lw, col in [("en.wikipedia", 1.4, NV), ("fr.wikipedia", 1, "#C39B47"), ("th.wikipedia", 0.8, G), ("ro.wikipedia", 0.8, "#52613D")]:
    x = mb[(mb.project == proj) & (mb.role == "article")].sort_values("day")
    axs[0].plot(x.day, norm(x, "2018-06"), lw=lw, color=col, label=proj.split(".")[0])
x = u(lb[lb.role == "former title"]).sort_values("day")
axs[1].plot(x.day, norm(x, "2020-07"), lw=1.4, color=G, label="en (former title)")
l26 = u(dd[dd.series.str.startswith("Little")])
for proj, role, lw, col, lab in [("en.wikipedia", "article", 1.4, G, "en article"), ("en.wikipedia", "redirect", 0.8, "#52613D", "en redirect"),
                                 ("nl.wikipedia", "article", 0.8, "#C39B47", "nl")]:
    x = l26[(l26.project == proj) & (l26.role == role)].sort_values("day")
    axs[2].plot(x.day, norm(x, "2026-10"), lw=lw, color=col, label=lab)
for a, t in zip(axs, ["(a) Mr. Bean, Jun–Aug 2018\nbase: June median day", "(b) Little Britain, Jun–Aug 2020\nbase: July median day",
                      "(c) Little Britain, Oct–Nov 2026\nbase: October median day"]):
    a.set_yscale("log"); a.axhline(1, color="#BBBBBB", lw=0.8, zorder=0); a.set_title(t, loc="left", fontsize=8)
    a.xaxis.set_major_locator(mdates.MonthLocator()); a.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    a.legend(frameon=False, fontsize=6.5, loc="upper right")
axs[0].set_ylabel("Daily user views ÷ base median day (log)")
fig.tight_layout(w_pad=1); fig.savefig(OUT / "fig4_spikes.pdf"); plt.close(fig)
print("figures written to", OUT)
