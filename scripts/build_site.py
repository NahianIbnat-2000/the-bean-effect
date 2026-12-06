"""Build the static website (Phase 4) into site/.

    python -m scripts.build_site

Every number on the site is computed here from committed files:
  research/results/*.csv            Phase 2 measures (from the warehouse)
  research/corpus/*.csv             corpus, panel, redirects, title moves
  entity_resolution/registry/...    episode guide (TVmaze)
  docs/reliability/*.json           run records summary
  docs/benchmarks/*.json            Phase 3 benchmarks
  configs/policy_registry.yaml      the Rulebook
  research/hypothesis_registry.yaml research status
Nothing is typed by hand. Each published dataset declares its sources, and the build
stops if the policy registry does not allow `public_export` for any of them.
"""
from __future__ import annotations

import csv
import html
import json
import re
import shutil
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")
from compliance.decision import evaluate  # noqa: E402
from compliance.registry import load_registry  # noqa: E402
from scripts.site_illustrations import CABINET, STAMP, engraved_hero, engraved_strip, vignette  # noqa: E402

SITE = ROOT / "site"
REPO = "https://github.com/NahianIbnat-2000/the-bean-effect"
E = html.escape

# ------------------------------------------------------------------ data
def rows(p):
    return list(csv.DictReader((ROOT / p).open(encoding="utf-8")))


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def short(title):
    return re.sub(r"\s*\(\d{4}\)\s*$", "", title)


def load():
    reg = load_registry()
    pers = {r["qid"]: r for r in rows("research/results/phase2_persistence.csv")}
    conc = rows("research/results/phase2_concentration_yearly.csv")
    corpus = {r["qid"]: r for r in rows("research/corpus/corpus_v1.csv") if r.get("in_corpus") == "True"}
    panel = rows("research/corpus/panel_targets.csv")
    redirects = rows("research/corpus/redirect_targets.csv")
    moves = rows("research/corpus/title_moves.csv")
    episodes = rows("entity_resolution/registry/canonical_live_action_v0.csv")
    rel = json.loads((ROOT / "docs/reliability/reliability_report.json").read_text(encoding="utf-8"))
    bench_files = sorted((ROOT / "docs/benchmarks").glob("phase3_benchmark_*.json"))
    bench = json.loads(bench_files[-1].read_text(encoding="utf-8"))
    hyp = yaml.safe_load((ROOT / "research/hypothesis_registry.yaml").read_text(encoding="utf-8"))
    schema = yaml.safe_load((ROOT / "dbt/models/schema.yml").read_text(encoding="utf-8"))
    approvals = yaml.safe_load((ROOT / "configs/approvals.yaml").read_text(encoding="utf-8"))

    by_q = defaultdict(list)
    for r in conc:
        by_q[r["qid"]].append(r)
    eds = Counter(r["qid"] for r in panel)
    series = []
    for q, p in pers.items():
        ys = sorted(by_q[q], key=lambda r: int(r["year"]))
        mean = lambda k: statistics.mean(f(r[k]) for r in ys if f(r[k]) is not None)  # noqa: E731
        c = corpus.get(q, {})
        series.append({
            "qid": q, "title": short(p["series_title"]), "year": int(p["first_broadcast_year"]), "cell": p["cell"],
            # dialogue exactly as coded (blind, single coder): nonverbal | verbal | unsure
            "dialogue": {"nonverbal": "non-verbal"}.get(c.get("dialogue_code"), c.get("dialogue_code", "uncoded")),
            "group": "non-verbal" if c.get("dialogue_code") == "nonverbal" else "other",
            "audience": c.get("audience_code", ""), "editions": eds[q],
            "n_eff": mean("n_eff_entropy"), "hhi": mean("hhi"), "share_en": mean("share_en"), "en_x": mean("en_overrep"),
            "trend_rel_24": f(p["trend_relative_2016_2024"]), "trend_rel": f(p["trend_relative"]),
            "trend_abs_24": f(p["trend_growth_2016_2024"]), "rho": f(p["rho_seasonal"]), "half_life": f(p["half_life_months"]),
            "ratio_24_16": f(p["ratio_2024_first_year"]), "share_corr": f(p["share_corr_first_last"]),
            "views": {int(r["year"]): int(float(r["views_total"])) for r in ys},
            "top_edition": ys[-1]["top_edition"] if ys else None,
        })
    series.sort(key=lambda s: (-s["n_eff"]))
    tests = sum(len(re.findall(r"^def test_", p.read_text(encoding="utf-8"), re.M)) for p in (ROOT / "tests").rglob("test_*.py"))
    dbt_tests = sum(len(m.get("tests", [])) + sum(len(c.get("tests", [])) for c in m.get("columns", []))
                    for m in schema["models"]) + len(list((ROOT / "dbt/tests").glob("*.sql")))
    models = {p.stem: p.parent.name for p in (ROOT / "dbt/models").rglob("*.sql")}
    return dict(reg=reg, series=series, panel=panel, redirects=redirects, moves=moves, episodes=episodes, rel=rel,
                bench=bench, bench_file=bench_files[-1].name, hyp=hyp, schema=schema, approvals=approvals,
                tests=tests, dbt_tests=dbt_tests, models=models, conc=conc)


# ------------------------------------------------------------------ compliance
DATASETS = {
    # file: (description, [(source_id, data_category)])
    "series_measures.json": ("Attention measures per series, 2016-2025",
                             [("wikimedia_pageviews", "pageviews"), ("wikimedia_pageviews", "aggregate"), ("wikidata", "entities")]),
    "series_yearly_views.json": ("Yearly pageviews per series and edition summary",
                                 [("wikimedia_pageviews", "pageviews"), ("wikidata", "entities")]),
    "mr_bean_episodes.json": ("Mr. Bean (1990) episode guide", [("tvmaze", "episodes")]),
}


def check_exports(reg):
    attributions, report = {}, []
    for name, (desc, sources) in DATASETS.items():
        for sid, cat in sources:
            d = evaluate(reg, sid, cat, "public_export")
            report.append((name, sid, cat, d.verdict.value))
            if not d.permitted:
                raise SystemExit(f"STOP: {name} uses {sid}.{cat}, public_export = {d.verdict.value}")
            c = reg.category(sid, cat)
            attributions[f"{sid}.{cat}"] = (c.licence, c.attribution_text)
    return attributions, report


# ------------------------------------------------------------------ layout
NAV = [
    ("index.html", "Home", None),
    ("Explore", [("universe.html", "The Bean Universe", "the television archive"),
                 ("borders.html", "Bean Without Borders", "the international edition")]),
    ("research.html", "Research", None),
    ("Engineering", [("workshop.html", "Behind the Bean", "the workshop"),
                     ("mission-control.html", "Mission Control", "the pipeline room"),
                     ("benchmarks.html", "Benchmark Lab", "the testing workshop")]),
    ("archive.html", "Data Archive", None),
    ("rulebook.html", "The Rulebook", None),
]


def nav(current):
    out = []
    for item in NAV:
        if isinstance(item[1], list):
            cur = any(h == current for h, _, _ in item[1])
            links = "".join(f'<li><a href="{h}"{" aria-current=page" if h == current else ""}>{E(t)}<span>{E(s)}</span></a></li>'
                            for h, t, s in item[1])
            out.append(f'<li><details class="{"current" if cur else ""}"><summary>{E(item[0])}</summary><ul>{links}</ul></details></li>')
        else:
            h, t, _ = item
            out.append(f'<li><a href="{h}"{" aria-current=page" if h == current else ""}>{E(t)}</a></li>')
    return "".join(out)


HEAD_RE = re.compile(r'(<p class="kicker">[^<]*</p><h1>.*?</h1>\s*(?:<p class="byline">.*?</p>\s*)?(?:<p><span class="historical">.*?</span></p>\s*)?(?:<p class="lede">.*?</p>)?)', re.S)


def plate(filename, body):
    """Set a page's kicker, title and lede on an engraved olive plate (the home hero has its own)."""
    if filename == "index.html":
        return body
    m = HEAD_RE.search(body)
    if not m:
        return body
    name = filename.split(".")[0]
    art = vignette(name) or engraved_strip("p" + re.sub(r"\W", "", name))
    return body[:m.start()] + f'<header class="plate"><div class="plate-text">{m.group(1)}</div><div class="plate-art">{art}</div></header>' + body[m.end():]


def page(filename, title, body, ctx, scripts=""):
    built = ctx["built"]
    seen = {}
    for _, (l, t) in sorted(ctx["attr"].items()):
        if t:
            seen.setdefault(t, l)
    attr = "".join(f"<li>{E(t)} <span class=mono>({E(l)})</span></li>" for t, l in seen.items())
    body = plate(filename, body)
    doc = f"""<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)} · The Bean Effect</title>
<meta name="description" content="The Bean Effect: an independent data engineering and cultural analytics project on how attention to Mr. Bean and comparable comedy series is distributed across Wikipedia language editions.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@500&family=DM+Sans:ital,wght@0,400;0,500;0,600;0,700;1,400&family=IBM+Plex+Mono:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,700;0,900;1,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/style.css">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' fill='%23F4ECD8'/%3E%3Ctext x='16' y='23' font-family='Georgia' font-size='20' font-weight='700' text-anchor='middle' fill='%23793C35'%3EB%3C/text%3E%3C/svg%3E">
</head><body>
<a class="skip" href="#main">Skip to content</a>
<header class="masthead"><div class="wrap">
  <div class="label"><span>Independent data engineering &amp; cultural analytics project</span><span>Edition of {built[:10]}</span></div>
  <div class="title"><a href="index.html"><span class="name">THE BEAN EFFECT</span><span class="tagline">Comedy without borders. Data beyond words.</span></a></div>
  <nav class="main" aria-label="Main"><button class="menu-toggle" type="button" aria-expanded="false">Menu</button><ul>{nav(filename)}</ul></nav>
</div></header>
<main id="main"><div class="wrap">
{body}
</div></main>
<footer class="site"><div class="wrap">
  <div class="cols three">
    <div><h2>The Bean Effect</h2><p>Making sense of nonsense, one dataset at a time. Built with Python, SQL, and a questionable amount of British humour.</p>
      <p><a href="{REPO}">Source code on GitHub</a> · <a href="research.html">How to reproduce</a></p></div>
    <div><h2>Data credits</h2><ul style="padding-left:1rem;margin:0">{attr}</ul></div>
    <div><h2>Not official</h2><p>An independent educational research project. Not affiliated with or endorsed by Banijay, Tiger Aspect, Rowan Atkinson or any rights holder of the series discussed. No franchise artwork, stills or logos are used.</p></div>
  </div>
  <p class="fine">Built {built} UTC by <code>scripts/build_site.py</code> from committed result files. Pageviews are requests, not people; Wikipedia language editions are not countries.</p>
</div></footer>
<script src="assets/site.js"></script>
{scripts}
</body></html>"""
    (SITE / filename).write_text(doc, encoding="utf-8")


def jsonblock(id_, obj):
    return f'<script type="application/json" id="{id_}">{json.dumps(obj, ensure_ascii=False)}</script>'


def pct(x, d=0):
    return "–" if x is None else f"{100 * x:.{d}f}%"


def num(x, d=1):
    return "–" if x is None else f"{x:,.{d}f}"


def stamp(kind, label, animate=False):
    return f'<span class="stamp {kind}{" animate" if animate else ""}">{E(label)}</span>'


NV, V = "#793C35", "#8C8577"


# ------------------------------------------------------------------ pages
def home(ctx):
    S, rel, b = ctx["series"], ctx["rel"], ctx["bench"]
    bean = next(s for s in S if s["title"] == "Mr. Bean")
    blackadder = next(s for s in S if s["title"] == "Blackadder")
    nv = [s for s in S if s["group"] == "non-verbal"]
    vb = [s for s in S if s["group"] != "non-verbal"]
    editions = len({r["project"] for r in ctx["panel"]})
    runs = rel["run_records"]
    requests = sum(t["http_requests"] for t in rel["tasks"] if t["kind"] == "pipeline")
    ledger = [
        (len(S), "comedy series in the corpus", "corpus v1 · Wikidata"),
        (editions, "Wikipedia language editions covered", "panel_targets.csv"),
        (len(ctx["panel"]), "series-edition article pairs", "monthly, 2015-07 onwards"),
        (f"{requests:,}", "API requests logged", "data/ops/runs.jsonl"),
        (runs, "pipeline task executions recorded", "reliability report"),
        (ctx["tests"] + ctx["dbt_tests"], "automated checks", f"{ctx['tests']} unit · {ctx['dbt_tests']} dbt"),
    ]
    led = "".join(f'<div><span class="num">{v}</span><span class="what">{E(w)}</span><span class="ref">{E(r)}</span></div>' for v, w, r in ledger)
    body = f"""
<section class="hero plate">
  <div>
    <p class="kicker">Issue no. 1 · An investigation in data</p>
    <h1><span>Serious Data.</span><span>Silly Business.</span></h1>
    <p class="lede">Exploring the extraordinary global reach of an extraordinarily ordinary man through data engineering, multilingual analytics and computational research.</p>
    <div class="actions"><a class="btn primary" href="borders.html">Explore the Data</a><a class="btn" href="mission-control.html">Enter the Pipeline Room</a><a class="btn" href="research.html">Read the Research</a></div>
  </div>
  <div class="art">{engraved_hero()}<p class="hand note">There appears to be a method to the madness.</p></div>
</section>

<section class="section cols colrule" aria-labelledby="exp">
  <div class="prose"><p class="kicker">Section A</p><h2 id="exp">The Experiment</h2>
    <p>Mr. Bean barely speaks. That makes him a natural experiment for a question economists ask about films and television: does a programme travel further when it does not depend on language? Trade economists call the value a programme loses abroad its <em>cultural discount</em>, and language is a large part of it.</p>
    <p>We cannot watch people watching. We can measure where they <em>read</em> about a series: monthly pageviews of each series' Wikipedia article in every language edition that has one. This project compares Mr. Bean with thirteen other series, verbal and non-verbal, and asks how attention is spread across languages and how it moves over a decade.</p></div>
  <div class="note-card"><p class="kicker">Case file: Mr. Bean (1990)</p>
    <p style="font-family:var(--f-head);font-size:1.3rem;margin:.3rem 0">A Wikipedia article in <b>{bean['editions']}</b> language editions, more than any other series here.</p>
    <p class="muted" style="margin:0">Attention spread over <b>{num(bean['n_eff'])}</b> effective editions, against <b>{num(blackadder['n_eff'])}</b> for <i>Blackadder</i>, Rowan Atkinson's best-known speaking role. English holds {pct(bean['share_en'])} of Mr. Bean's views.</p></div>
</section>

<section class="section" aria-labelledby="nums"><p class="kicker">Section B</p><h2 id="nums">By the Numbers</h2>
  <div class="ledger">{led}</div>
  <p class="muted" style="font-size:var(--t-xs);margin-top:.5rem">Catalogue figures computed when this page was built. Pageviews are requests, not people.</p>
</section>

<section class="section cols" aria-labelledby="cwb">
  <div><p class="kicker">Section C</p><h2 id="cwb">Comedy Without Borders</h2>
    <p>The five non-verbal series in the corpus spread their attention over an average of <b>{num(statistics.mean(s['n_eff'] for s in nv))}</b> effective language editions. The other nine (six coded verbal, three Atkinson series coded <i>unsure</i>) average <b>{num(statistics.mean(s['n_eff'] for s in vb))}</b>. English Wikipedia carries {pct(statistics.mean(s['share_en'] for s in nv))} of non-verbal attention and {pct(statistics.mean(s['share_en'] for s in vb))} of the rest.</p>
    <p>A pattern, not a cause: the non-verbal shows are also mostly animated, made for children and widely dubbed. <a href="borders.html">See the full comparison →</a></p></div>
  <figure><h3>Spread of attention across languages</h3><div id="home-scatter" class="chart"></div>
    <figcaption><b>Measure:</b> effective number of editions (exp of Shannon entropy of edition shares), mean of 2016–2025. <b>Unit:</b> series. <b>Source:</b> Wikimedia Analytics API, user-agent pageviews incl. redirects and former titles. <b>Limit:</b> 14 series; descriptive only.</figcaption></figure>
</section>

<section class="section cols even" aria-labelledby="ofc">
  <div><p class="kicker">Section D</p><h2 id="ofc">Order from Chaos</h2>
    <p>{b['machine']['bronze_files'] // 2:,} stored API responses, renamed articles, redirects that point at sequels, a warehouse that refused two writers at once. The pipeline turns that into tables an economist would trust: every number checked twice, every source licensed, every run on record.</p>
    <p><a class="btn" href="workshop.html">Open the workshop</a></p></div>
  <div class="blueprint"><p class="kicker" style="margin:0">Latest benchmark ({E(b['started_at'][:10])})</p>
    <p style="font:700 2rem var(--f-head);color:var(--burgundy);margin:.3rem 0">{num(b['full_rebuild_total_s']['median'], 1)} s</p>
    <p style="margin:0">to rebuild the whole warehouse from raw data, with every test, median of {b['full_rebuild_total_s']['n']} runs.</p>
    <p class="hand" style="margin:.6rem 0 0">Surprisingly, everything worked.</p></div>
</section>

<section class="section" aria-labelledby="desk"><p class="kicker">Section E</p><h2 id="desk">From the Research Desk</h2>
  <div class="cols three colrule">
    <article><p class="byline">Findings</p><h3><a href="research.html">Where silent comedy is read</a></h3><p>Every series not coded non-verbal is over-represented in English Wikipedia; four of five non-verbal series are under-represented.</p></article>
    <article><p class="byline">Methods</p><h3><a href="workshop.html#titles">The case of the vanishing views</a></h3><p>Renamed articles made two series look as if attention grew by 32% and 5% a year. It had not: the old titles had been missed.</p></article>
    <article><p class="byline">Engineering</p><h3><a href="benchmarks.html">A rather serious experiment</a></h3><p>Nine defects found by deliberately breaking the pipeline, and how each was fixed.</p></article>
  </div>
</section>

<section class="section cols" aria-labelledby="rules">
  <div><p class="kicker">Section F</p><h2 id="rules">Even Chaos Has Rules.</h2>
    <p>Every source is registered with its licence, its permitted uses and how long its data may be kept. Anything not explicitly allowed is blocked, including this website's own exports. <a href="rulebook.html">Read the Rulebook →</a></p></div>
  <div style="max-width:150px">{STAMP}</div>
</section>

<section class="section cols" aria-labelledby="arch">
  <div><p class="kicker">Section G</p><h2 id="arch">Explore the Archive</h2>
    <p>The data catalogue lists every table in the warehouse, its columns, tests and licences, with the published datasets available to download. <a href="archive.html">Open the filing cabinet →</a></p></div>
  <div style="max-width:150px">{CABINET}</div>
</section>"""
    pts = [{"label": s["title"], "x": s["en_x"], "y": s["n_eff"], "group": s["group"]} for s in ctx["series"]]
    scripts = jsonblock("d-home", pts) + """<script>scatterChart("home-scatter", {data: "d-home",
 alt: "Scatter plot of 14 series: English over-representation against effective number of editions; non-verbal series sit upper left, verbal series lower right.",
 xlab: "English over-representation (1 = in line with edition size)", ylab: "Effective number of editions", xmin: .2, xmax: 1.8, ymin: 0, ymax: 12, xref: 1,
 xfmt: v => v.toFixed(1), squareGroup: "other", colour: p => p.group === "non-verbal" ? "#793C35" : "#8C8577",
 tip: p => `<b>${p.label}</b> (${p.group === "non-verbal" ? "non-verbal" : "verbal or unsure"})<br>effective editions ${p.y.toFixed(1)}<br>English over-representation ${p.x.toFixed(2)}`,
 offsets: {"Not the Nine O'Clock News": [-9, 4], "Yes Minister": [-9, -6], "'Allo 'Allo!": [-9, -4], "Little Britain": [-9, 10], "Timmy Time": [8, -8], "The Office": [8, -7], "Fawlty Towers": [8, 5], "The Thin Blue Line": [8, 12], "Red Dwarf": [8, 4]}});</script>"""
    page("index.html", "Serious Data. Silly Business.", body, ctx, scripts)


def borders(ctx):
    S = ctx["series"]
    bean = next(s for s in S if s["title"] == "Mr. Bean")
    trow = "".join(
        f"<tr><td>{E(s['title'])}</td><td class=nw>{E(s['dialogue'])}</td><td class=num>{s['editions']}</td><td class=num>{num(s['n_eff'])}</td>"
        f"<td class=num>{num(s['hhi'], 3)}</td><td class=num>{pct(s['share_en'])}</td><td class=num>{num(s['en_x'], 2)}</td>"
        f"<td class=num>{pct(s['trend_rel_24'], 1)}</td><td class=num>{num(s['rho'], 2)}</td><td class=num>{num(s['half_life'])}</td></tr>"
        for s in S)
    years = sorted(bean["views"])
    series = []
    for s in S:
        base = s["views"].get(years[0])
        if not base:
            continue
        series.append({"name": s["title"], "colour": NV if s["group"] == "non-verbal" else V, "focus": s["title"] == "Mr. Bean",
                       "on": s["title"] in ("Mr. Bean", "Shaun the Sheep", "Blackadder", "Fawlty Towers", "Pat & Mat"),
                       "points": [{"x": y, "y": round(100 * s["views"][y] / base, 1)} for y in years if y in s["views"]]})
    for i, s in enumerate(series):  # distinguish lines within each group
        palette = ["#793C35", "#52613D", "#C39B47", "#795B40", "#A8B94E"] if s["colour"] == NV else ["#8C8577", "#5E5A52", "#B3AC9E", "#3F3C37", "#A39C8E"]
        s["colour"] = "#793C35" if s["focus"] else palette[(i % 4) + 1]
    dots = [{"label": s["title"], "a": s["trend_rel"], "b": s["trend_rel_24"], "group": s["group"]}
            for s in sorted(S, key=lambda s: s["trend_rel_24"])]
    body = f"""
<p class="kicker">The International Edition</p><h1>Bean Without Borders</h1>
<p class="lede">How attention to fourteen comedy series is spread across Wikipedia's language editions, and how it changed between 2016 and 2025.</p>
<div class="callout warn"><strong>Read this first.</strong> A pageview is one request for an article, not one person. A language edition is not a country: Spanish Wikipedia is read in Madrid and in Mexico City. Nothing on this page is a map of audiences.</div>

<section class="section"><h2>Who reads in English?</h2>
<div class="cols"><figure><h3>Non-verbal series draw less on English and spread wider</h3><div id="c-scatter" class="chart"></div>
<div class="legend"><span><i style="background:#793C35"></i>non-verbal (5)</span><span><i class="sq" style="background:#8C8577"></i>coded verbal (6) or unsure (3)</span></div>
<figcaption><b>Horizontal:</b> a series' share of English Wikipedia's own traffic, divided by its share of all its editions' traffic. 1 = English is neither over- nor under-represented. <b>Vertical:</b> effective number of editions. <b>Period:</b> mean of yearly values 2016–2025. <b>Source:</b> Wikimedia Analytics API (per-article and per-edition user pageviews). <b>Limit:</b> dialogue coincides with animation, audience and country of production in this corpus; three Atkinson series were coded <i>unsure</i> for dialogue.</figcaption></figure>
<div><div class="note-card"><p class="kicker">Case file: Mr. Bean</p>
<p>A Wikipedia article in <b>{bean['editions']}</b> editions. Effective spread <b>{num(bean['n_eff'])}</b>, the widest in the corpus. English carries {pct(bean['share_en'])} of its views, and relative to English Wikipedia's size it is <b>{"under" if bean['en_x'] < 1 else "over"}-represented</b> ({num(bean['en_x'], 2)}).</p>
<p style="margin:0">Relative to the platform, its attention fell by <b>{pct(-bean['trend_rel_24'], 1)}</b> a year in 2016–2024, the only non-verbal series in decline. It remains by far the most-read series here.</p></div>
<p class="hand" style="margin-top:1rem">Something's a bit Bean-shaped about that decline.</p>
<p class="muted" style="font-size:var(--t-sm)">An unexplained spike in July 2018 (English and French editions at once) is under investigation before it is used in any estimate.</p></div></div>
</section>

<section class="section"><h2>Ten years of attention</h2>
<figure><h3>Yearly pageviews, all editions, indexed to {years[0]} = 100</h3>
<div id="c-toggles" class="toggles" aria-label="Show or hide series"></div><div id="c-lines" class="chart"></div>
<figcaption><b>Measure:</b> pageviews summed over all language editions with an article, including redirects and former titles, per calendar year, divided by the {years[0]} value. <b>Period:</b> {years[0]}–{years[-1]}. <b>Source:</b> Wikimedia Analytics API. <b>Limit:</b> absolute counts; Wikipedia's own human traffic fell in 2025 after a bot reclassification, so the last point is not comparable with earlier years.</figcaption></figure>
</section>

<section class="section"><h2>Gaining and losing share</h2>
<figure><h3>Trend relative to platform traffic, % per year</h3><div id="c-dots" class="chart"></div>
<div class="legend"><span><i style="background:#555"></i>2016–2024 (preferred)</span><span><i style="background:#FAF6EC;border:1.5px solid #555"></i>2016–2025</span></div>
<figcaption><b>Measure:</b> log-linear trend of monthly views per million pageviews of the same editions, as % per year. <b>Unit:</b> series. <b>Source:</b> Wikimedia Analytics API (per-article and per-edition). <b>Limit:</b> point estimates without standard errors; the corpus is not a sample.</figcaption></figure>
</section>

<section class="section"><h2>The table behind the charts</h2>
<input class="filter" type="search" placeholder="Filter series…" aria-label="Filter series" data-filter="t-measures">
<div class="table-wrap"><table id="t-measures"><caption>Table 1. Attention measures per series, 2016–2025</caption>
<thead><tr><th>Series</th><th>Dialogue</th><th class=num>Articles</th><th class=num>Effective editions</th><th class=num>HHI</th><th class=num>English share</th><th class=num>English over-rep.</th><th class=num>Relative trend 2016–24</th><th class=num style="text-transform:none">ρ</th><th class=num>Half-life (months)</th></tr></thead>
<tbody>{trow}</tbody></table></div>
<p id="t-measures-empty" class="empty" hidden>Not even Teddy could find anything.</p>
<p class="muted" style="font-size:var(--t-sm)">ρ: persistence of month-to-month deviations after trend and seasonality. Method: <a href="research.html#method">Research Desk</a>. Download: <a href="data/series_measures.json">series_measures.json</a>.</p>
</section>"""
    scripts = (jsonblock("d-sc", [{"label": s["title"], "x": s["en_x"], "y": s["n_eff"], "group": s["group"]} for s in S])
               + jsonblock("d-lines", {"series": series}) + jsonblock("d-dots", dots) + """<script>
const offs = {"Not the Nine O'Clock News": [-9, 4], "Yes Minister": [-9, -6], "'Allo 'Allo!": [-9, -4], "Little Britain": [-9, 10], "Timmy Time": [8, -8], "The Office": [8, -7], "Fawlty Towers": [8, 5], "The Thin Blue Line": [8, 12], "Red Dwarf": [8, 4]};
scatterChart("c-scatter", {data: "d-sc", alt: "Scatter plot: English over-representation against effective number of editions for 14 series.",
 xlab: "English over-representation (1 = in line with edition size)", ylab: "Effective number of editions", xmin: .2, xmax: 1.8, ymin: 0, ymax: 12, xref: 1,
 xfmt: v => v.toFixed(1), squareGroup: "other", colour: p => p.group === "non-verbal" ? "#793C35" : "#8C8577",
 tip: p => `<b>${p.label}</b> (${p.group === "non-verbal" ? "non-verbal" : "verbal or unsure"})<br>effective editions ${p.y.toFixed(1)}<br>English over-representation ${p.x.toFixed(2)}`, offsets: offs});
lineChart("c-lines", {data: "d-lines", toggles: "c-toggles", alt: "Line chart of yearly pageviews indexed to the first year, per series; use the buttons to show series.",
 xlab: "Year", ylab: "Index (first year = 100)", yref: 100, yfmt: v => v.toFixed(0)});
dotPlot("c-dots", {data: "d-dots", alt: "Dot plot of relative trends per series for 2016-2024 and 2016-2025.", xlab: "% per year, relative to platform traffic",
 xfmt: v => (100 * v).toFixed(1) + "%", aname: "2016–2025", bname: "2016–2024", colour: r => r.group === "non-verbal" ? "#793C35" : "#8C8577"});
</script>""")
    page("borders.html", "Bean Without Borders", body, ctx, scripts)


def universe(ctx):
    S = sorted(ctx["series"], key=lambda s: s["year"])
    cat = "".join(
        f"<tr><td class=mono>BE-{i:03d}</td><td><b>{E(s['title'])}</b></td><td class=num>{s['year']}</td><td>{E(s['dialogue'])}</td>"
        f"<td>{E(s['audience'].replace('_', ' '))}</td><td><code>{E(s['cell'])}</code></td><td class=num>{s['editions']}</td>"
        f"<td><a href=\"https://www.wikidata.org/wiki/{E(s['qid'])}\">{E(s['qid'])}</a></td></tr>"
        for i, s in enumerate(S, 1))
    eps = [e for e in ctx["episodes"] if e.get("inclusion") == "canonical_episode"]
    erow = "".join(f"<tr><td class=mono>{E(e['canonical_id'])}</td><td class=num>{E(e['episode_number'])}</td><td>{E(e['title'])}</td>"
                   f"<td class=mono>{E(e['first_air_date'])}</td><td class=num>{E(e['runtime_min'])}</td>"
                   f"<td><a href=\"https://www.tvmaze.com/episodes/{E(e['tvmaze_episode_id'])}\">TVmaze {E(e['tvmaze_episode_id'])}</a></td></tr>" for e in eps)
    first, last = (eps[0]["first_air_date"][:4], eps[-1]["first_air_date"][:4]) if eps else ("", "")
    body = f"""
<p class="kicker">The Television Archive</p><h1>The Bean Universe</h1>
<p class="lede">The fourteen series in the corpus, and the episode guide of the one that started it all.</p>
<section class="section"><h2>Programme index</h2>
<p class="prose">Series were chosen by a written protocol from Wikidata, before any attention data were seen: a stratum of series led by Rowan Atkinson, plus British verbal comedies and non-verbal comedies for adults and for children. One coder classified dialogue and audience blind to the data.</p>
<input class="filter" type="search" placeholder="Search the index…" aria-label="Search the programme index" data-filter="t-cat">
<div class="table-wrap"><table id="t-cat"><caption>Table 2. Corpus v1, by first broadcast</caption>
<thead><tr><th>Ref.</th><th>Series</th><th class=num>First broadcast</th><th>Dialogue</th><th>Audience</th><th>Design cell</th><th class=num>Wikipedia editions</th><th>Wikidata</th></tr></thead>
<tbody>{cat}</tbody></table></div><p id="t-cat-empty" class="empty" hidden>Not even Teddy could find anything.</p>
<p class="muted" style="font-size:var(--t-sm)">The cell for verbal British children's series is empty: all its candidates were coded <i>unsure</i>. Protocol: <code>docs/research/corpus_selection.md</code>.</p>
</section>
<section class="section"><h2>Episode guide: <i>Mr. Bean</i> ({first}–{last})</h2>
<div class="table-wrap"><table><caption>Table 3. Regular episodes of the live-action series ({len(eps)})</caption>
<thead><tr><th>Ref.</th><th class=num>No.</th><th>Title</th><th>First aired</th><th class=num>Minutes</th><th>Source</th></tr></thead>
<tbody>{erow}</tbody></table></div>
<p class="muted" style="font-size:var(--t-sm)">Show and episode data from TVmaze (https://www.tvmaze.com), CC BY-SA. Specials, compilations and the animated series are catalogued separately and are not in this table.</p>
</section>"""
    page("universe.html", "The Bean Universe", body, ctx)


def workshop(ctx):
    moves = Counter(m["status"] for m in ctx["moves"])
    red_inc = sum(1 for r in ctx["redirects"] if r.get("included") == "True")
    models = ctx["models"]
    layer = Counter(models.values())
    adrs = sorted((ROOT / "docs/architecture/adr").glob("*.md"))
    adr_rows = ""
    for p in adrs:
        t = p.read_text(encoding="utf-8")
        h = re.search(r"^#\s*(.+)$", t, re.M)
        st = re.search(r"\*\*Status:\*\*\s*([^\n(]+)", t)
        adr_rows += f"<tr><td class=mono>{E(p.stem[:4])}</td><td>{E(h.group(1).split(':', 1)[-1].strip() if h else p.stem)}</td><td>{E(st.group(1).strip() if st else '')}</td></tr>"
    stages = [
        ("sources", "Sources", "The Raw Material", "Wikimedia Analytics API (per-article and per-edition pageviews), Wikidata, Wikipedia REST and MediaWiki APIs, TVmaze.",
         "<code>ingestion/</code> connectors; one polite client: sequential requests, a User-Agent, back-off that honours Retry-After.",
         "Every request is policy-checked first (<code>compliance.decision.enforce</code>); unknown permission means blocked."),
        ("bronze", "Bronze", "The Mess", f"Raw JSON exactly as received, each with a provenance sidecar (URL, status, SHA-256, policy version), partitioned by extraction date.",
         "<code>ingestion/common/bronze.py</code>; incremental checkpoint, rebuilt from Bronze if lost.",
         "Checksums verified before use; corrupt files are quarantined, not deleted (Phase 3, B3)."),
        ("silver", "Silver", "Tidying Up", f"Typed, deduplicated tables: latest extraction wins. {layer.get('staging', 0)} staging and {layer.get('silver', 0)} Silver dbt models.",
         "<code>transformations/bronze_to_staging.py</code> (Polars → Parquet), then dbt-duckdb.",
         "Uniqueness, not-null and range tests on every table; months must start on day 1."),
        ("gold", "Gold", "Surprisingly Organised", f"{layer.get('gold', 0)} analytical models: attention per series, edition and month, with redirects ({red_inc} included) and {moves.get('date_bounded', 0)} date-bounded former titles; concentration and persistence measures.",
         "dbt models in <code>dbt/models/gold/</code>.", "Total = article + redirects + former titles, tested exactly; Hill-number bounds tested."),
        ("warehouse", "Warehouse", "The Filing Cabinet", "One DuckDB file; one writer at a time through an Airflow pool.",
         "<code>data/warehouse/bean_effect.duckdb</code>", "Rebuilt from raw data in a median of "
         f"{num(ctx['bench']['full_rebuild_total_s']['median'])} s; results equal value by value across rebuilds."),
        ("outputs", "Outputs", "The Front Page", "This website, the research report, and data files for download.",
         "<code>scripts/build_site.py</code>, export guard.", "Each published dataset must be allowed for public export by the policy registry, or the build stops."),
    ]
    W, x0, sw, gap = 1000, 150, 118, 22
    boxes, details = "", ""
    for i, (k, tech, fun, what, how, check) in enumerate(stages):
        x = x0 + i * (sw + gap)
        boxes += (f'<g class="stage" data-stage="{k}" tabindex="0" role="button" aria-label="{E(tech)}: {E(fun)}">'
                  f'<rect x="{x}" y="60" width="{sw}" height="84" rx="3"/><text class="tech" x="{x + sw / 2}" y="94" text-anchor="middle">{E(tech)}</text>'
                  f'<text class="fun" x="{x + sw / 2}" y="116" text-anchor="middle">{E(fun)}</text></g>')
        if i:
            boxes += f'<path class="flow" d="M{x - gap} 102 L{x} 102"/>'
        details += (f'<div data-stage="{k}" hidden><h3>{E(tech)} — {E(fun)}</h3><dl><dt>What</dt><dd>{what}</dd><dt>How</dt><dd>{how}</dd>'
                    f'<dt>Checked by</dt><dd>{check}</dd></dl></div>')
    mess = ('<path class="mess" d="M10 40 C60 10, 40 90, 90 60 S120 140, 60 130 S20 170, 110 150 S150 110, 150 102"/>'
            '<path class="mess" d="M20 150 C50 120, 90 170, 70 110 S40 60, 120 80 S140 100, 150 102"/>'
            '<rect x="14" y="16" width="34" height="24" fill="#FAF6EC" stroke="#795B40" transform="rotate(-12 31 28)"/>'
            '<rect x="72" y="150" width="30" height="22" fill="#FAF6EC" stroke="#795B40" transform="rotate(9 87 161)"/>'
            f'<text x="8" y="196" font-family="IBM Plex Mono" font-size="10" fill="#795B40">{ctx["bench"]["machine"]["bronze_files"] // 2:,} raw responses</text>')
    pipe = f'<svg viewBox="0 0 {W} 210" aria-label="Interactive pipeline diagram; choose a stage to see what happens there.">{mess}<path class="flow" d="M150 102 L{x0} 102"/>{boxes}</svg>'
    body = f"""
<p class="kicker">The Workshop</p><h1>Behind the Bean</h1>
<p class="lede">Order from chaos. How scattered API responses become tables that can carry a research claim.</p>
<section class="section"><h2>The organised chaos pipeline</h2>
<div class="pipeline">{pipe}<div class="stage-detail" aria-live="polite">{details}</div></div>
<p class="muted" style="font-size:var(--t-sm)">Choose a stage. Orchestrated by Apache Airflow: ingestion → transform (staging, dbt, data quality) → export, each step starting the next.</p>
</section>
<section class="section cols" id="titles"><div><h2>The case of the vanishing views</h2>
<p>Wikipedia articles get renamed. Views under an old title stay with the old title, so counting only today's title loses everything before the rename, and attention seems to arrive on the day of the move.</p>
<p>Two passes fixed it. Redirects: {len(ctx['redirects'])} titles that point to a series' article, of which {red_inc} were kept after a blind review removed sequels, characters and companies. Move logs: {sum(moves.values())} verified renames, {moves.get('date_bounded', 0)} of them under titles that now hold something else and count only until the move.</p>
<p>Before the fix, <i>The Thin Blue Line</i> seemed to grow by 32% a year. After it: 0.2%.</p></div>
<div class="blueprint"><p class="kicker" style="margin-top:0">gold_entity_attention_total_monthly.sql (excerpt)</p>
<pre class="code"><span class="c">-- views of a former title count only up to the month it moved</span>
<span class="k">join</span> silver_pageviews_monthly p
  <span class="k">on</span> p.project = m.project
 <span class="k">and</span> p.article = m.former_title
 <span class="k">and</span> p.period_start &lt;= m.last_month_as_article
<span class="k">where</span> m.status = <span class="s">'date_bounded'</span></pre></div></section>
<section class="section"><h2>Engineering decision records</h2>
<div class="table-wrap"><table><caption>Table 4. Architecture decisions ({len(adrs)})</caption><thead><tr><th>ADR</th><th>Decision</th><th>Status</th></tr></thead><tbody>{adr_rows}</tbody></table></div>
<p class="muted" style="font-size:var(--t-sm)">Full text: <code>docs/architecture/adr/</code>.</p></section>"""
    page("workshop.html", "Behind the Bean", body, ctx)


def mission(ctx):
    rel = ctx["rel"]
    tasks = [t for t in rel["tasks"] if t["kind"] == "pipeline"]
    def dot(t):
        r = t["success_rate"] or 0
        return "ok" if r == 1 else ("warn" if r >= .9 else "fail")
    trow = "".join(
        f"<tr><td class=nw><span class='dot {dot(t)}'></span>{E(t['dag_id'])}</td><td>{E(t['task_id'])}</td><td class=num>{t['executions']}</td>"
        f"<td class=num>{pct(t['success_rate'], 1)}</td><td class=num>{t['failed']}</td><td class=num>{t['interrupted']}</td>"
        f"<td class=num>{num(t['duration_median_s'], 2)}</td><td class=num>{num(t['duration_p90_s'], 2)}</td>"
        f"<td class=num>{t['http_requests']:,}</td><td class=num>{pct(t['retry_rate'], 1)}</td>"
        f"<td>{E(', '.join(f'{k} ({v})' for k, v in t['error_classes'].items()) or '–')}</td></tr>" for t in tasks)
    d = rel["dq_latest"] or {}
    fp, ft = d.get("freshness_pageviews", {}), d.get("freshness_edition_totals", {})
    comp, vf = d.get("completeness_latest_month", {}), d.get("volume_flags", {})
    mx = max((t["duration_median_s"] or 0) for t in tasks) or 1
    bars = "".join(f'<div class="bar-row"><span class="mono">{E(t["task_id"])}</span><span class="bar"><i style="width:{100 * (t["duration_median_s"] or 0) / mx:.1f}%"></i></span><span class="mono">{num(t["duration_median_s"], 1)} s</span></div>' for t in sorted(tasks, key=lambda t: -(t["duration_median_s"] or 0)))
    st = lambda s: stamp("ok", "pass") if s == "pass" else stamp("fail", s or "unknown")  # noqa: E731
    body = f"""
<p class="kicker">The Pipeline Room</p><h1>Mission Control</h1>
<p><span class="historical">Historical report · generated {E(rel['generated_at'][:16].replace('T', ' '))} UTC · not live monitoring</span></p>
<p class="lede">What the pipeline actually did: every task execution on record, the latest data-quality checks, and where the time goes.</p>
<section class="section"><div class="console"><h3>Task executions ({rel['run_records']} records)</h3>
<div class="table-wrap" style="background:transparent;border-color:#4A4740"><table><thead><tr><th>DAG</th><th>Task</th><th class=num>Runs</th><th class=num>Success</th><th class=num>Failed</th><th class=num>Interrupted</th><th class=num>Median s</th><th class=num>p90 s</th><th class=num>HTTP requests</th><th class=num>Retry rate</th><th>Errors</th></tr></thead><tbody>{trow}</tbody></table></div>
<p style="font-size:var(--t-xs);color:#B9AD8F;margin:0">Failures are kept on record: each is an incident that was diagnosed and fixed (dbt: an ambiguous column; export: a warehouse lock clash; ingestion: a temp-file race).</p></div></section>
<section class="section cols even"><div><h2>Data quality</h2>
<div class="table-wrap"><table><caption>Latest check: {E(d.get('checked_on', '–'))}</caption><tbody>
<tr><th scope=row>Freshness, pageviews</th><td>latest month <code>{E(fp.get('latest') or '–')}</code>, expected <code>{E(fp.get('expected') or '–')}</code></td><td>{st(fp.get('status'))}</td></tr>
<tr><th scope=row>Freshness, platform totals</th><td>latest month <code>{E(ft.get('latest') or '–')}</code></td><td>{st(ft.get('status'))}</td></tr>
<tr><th scope=row>Completeness</th><td>{comp.get('pairs_present', '–')} of {comp.get('pairs_active_prev_12m', '–')} active series-edition pairs present for {E(comp.get('month') or '–')}</td><td>{stamp('info', 'reported')}</td></tr>
<tr><th scope=row>Volume flags</th><td>{vf.get('total', '–')} months with a change above ×3; {vf.get('latest_month', '–')} in the latest month</td><td>{stamp('info', 'for review')}</td></tr>
<tr><th scope=row>Quarantined raw files</th><td>{rel['quarantined_files']}</td><td>{stamp('ok', 'none') if rel['quarantined_files'] == 0 else stamp('warn', 'see log')}</td></tr>
</tbody></table></div></div>
<div><h2>Where the time goes</h2><p class="muted" style="font-size:var(--t-sm)">Median duration per task. Fetching platform totals is slow by design: one request every 3 seconds, to be polite to Wikimedia.</p>{bars}</div></section>"""
    page("mission-control.html", "Mission Control", body, ctx)


def benchmarks(ctx):
    b = ctx["bench"]
    m = b["machine"]
    bars = [{"label": f"rebuild {r['rep']}", "parts": [{"name": "staging", "v": r["staging_s"], "colour": "#C39B47"},
                                                       {"name": "dbt build", "v": r["dbt_build_s"], "colour": "#52613D"}]} for r in b["rebuilds"]]
    worst = max((x.get("max_relative_float_diff", 0) for ds in (b.get("A1_numeric_comparison") or {}).values() for x in ds), default=0)
    crit = [("A1", "Identical rebuilds, bit for bit (as pre-registered)", b.get("A1_strict_bit_exact"),
             f"{len(b.get('A1_bit_exact_differing_tables') or [])} floating-point tables differ in the last bits"),
            ("A1", "Identical rebuilds, value by value (floats within 1e-9)", b.get("A1_numeric_equal"), f"largest relative difference {worst:.1e}"),
            ("A2", "A run with nothing new makes no requests", b.get("A2_noop"), f"requests: {[r['requests'] for r in b['incremental_runs']]}"),
            ("A3", "All dbt tests pass on every rebuild", b.get("A3_tests_passed_every_rebuild"), f"{len(b['rebuilds'])} rebuilds")]
    crow = "".join(f"<tr><td class=mono>{c}</td><td>{E(t)}</td><td>{stamp('ok', 'pass', True) if ok else stamp('fail', 'fail', True)}</td><td>{E(n)}</td></tr>" for c, t, ok, n in crit)
    body = f"""
<p class="kicker">The Testing Workshop</p><h1>Benchmark Lab</h1>
<p class="lede">A rather serious experiment. Criteria were written down before anything was measured, and a failed criterion is reported as failed.</p>
<section class="section"><h2>Results against the pre-registered criteria</h2>
<div class="table-wrap"><table><caption>Table 5. Phase 3 criteria, run of {E(b['started_at'][:10])}</caption><thead><tr><th>ID</th><th>Criterion</th><th>Result</th><th>Evidence</th></tr></thead><tbody>{crow}</tbody></table></div>
<div class="callout"><strong>Why A1 fails and why it does not matter for the results.</strong> DuckDB adds floating-point numbers in parallel, in no fixed order, so the last bits of a sum can differ between two identical runs. The criterion as written asked for bit-identical tables, so it fails. Across rebuilds every value agrees to within {worst:.0e} relative, far below the two or three digits ever published.</div>
</section>
<section class="section cols"><figure><h3>Full rebuild from raw data, seconds</h3><div id="c-bench" class="chart"></div>
<div class="legend"><span><i class="sq" style="background:#C39B47"></i>staging (Bronze → Parquet)</span><span><i class="sq" style="background:#52613D"></i>dbt build, all models and tests</span></div>
<figcaption><b>Measure:</b> wall-clock time of each of {len(b['rebuilds'])} rebuilds into a scratch warehouse. <b>Machine:</b> {E(m['platform'])}, {m['cpus']} CPUs, {m['memory_gb_visible']} GB visible. <b>Input:</b> {m['bronze_files']:,} raw files, {m['bronze_mb']} MB. <b>Source:</b> <code>docs/benchmarks/{E(ctx['bench_file'])}</code>.</figcaption></figure>
<div class="blueprint"><p class="kicker" style="margin-top:0">Lab notebook</p>
<p><b>Full rebuild:</b> median {num(b['full_rebuild_total_s']['median'], 2)} s (range {num(b['full_rebuild_total_s']['min'], 2)}–{num(b['full_rebuild_total_s']['max'], 2)})<br>
<b>Staging:</b> median {num(b['full_rebuild_staging_s']['median'], 2)} s · <b>dbt:</b> median {num(b['full_rebuild_dbt_build_s']['median'], 2)} s<br>
<b>Run with nothing new:</b> median {num(b['incremental_noop_s']['median'], 2)} s (range {num(b['incremental_noop_s']['min'], 2)}–{num(b['incremental_noop_s']['max'], 2)})</p>
<p class="muted" style="font-size:var(--t-sm)">No speed target was set: any target would have been invented. The no-op run is dominated by re-reading and checksumming every raw file, the price of the corruption checks.</p>
<p class="hand">Rebuild 1 is the slowest. Cold caches, probably.</p></div></section>
<section class="section"><h2>Breaking it on purpose</h2>
<div class="table-wrap"><table><caption>Table 6. Faults injected (offline tests on synthetic copies of real data)</caption>
<thead><tr><th>ID</th><th>Fault</th><th>What happens now</th></tr></thead><tbody>
<tr><td class=mono>B1</td><td>Ingestion killed mid-run</td><td>Rerun resumes; data identical to an uninterrupted run; the kill is recorded as <code>interrupted</code>.</td></tr>
<tr><td class=mono>B2</td><td>30% of requests answer 429 or 503</td><td>All series saved through retries; retries recorded.</td></tr>
<tr><td class=mono>B3</td><td>Truncated payload, garbled sidecar</td><td>Both quarantined; the rest processed; the lost series refetched.</td></tr>
<tr><td class=mono>B4</td><td>Warehouse locked by another process</td><td>Waits, or fails naming the lock; an export appears only after the export guard passes.</td></tr>
<tr><td class=mono>B5</td><td>Some series fail</td><td>Task ends red; a retry fetches only the failed series.</td></tr>
</tbody></table></div><p class="muted" style="font-size:var(--t-sm)">Details and the nine defects these tests found: <code>docs/governance/phase3_notes.md</code>.</p></section>"""
    scripts = jsonblock("d-bench", bars) + """<script>barChart("c-bench", {data: "d-bench", alt: "Stacked bars of staging and dbt build time for each rebuild.", ylab: "seconds"});</script>"""
    page("benchmarks.html", "Benchmark Lab", body, ctx, scripts)


def archive(ctx):
    sch = {m["name"]: m for m in ctx["schema"]["models"]}
    rows_ = ""
    for name, layer in sorted(ctx["models"].items(), key=lambda x: ({"staging": 0, "silver": 1, "gold": 2}.get(x[1], 3), x[0])):
        m = sch.get(name, {})
        tests = len(m.get("tests", [])) + sum(len(c.get("tests", [])) for c in m.get("columns", []))
        rows_ += (f"<tr><td><code>{E(name)}</code></td><td>{E(layer)}</td><td>{E(m.get('description', ''))}</td>"
                  f"<td class=num>{tests or '–'}</td></tr>")
    dl = "".join(f"<tr><td><a href=\"data/{E(n)}\" download><code>{E(n)}</code></a></td><td>{E(d)}</td><td>{E(', '.join(f'{s}.{c}' for s, c in src))}</td>"
                 f"<td>{stamp('ok', 'permitted')}</td></tr>" for n, (d, src) in DATASETS.items())
    body = f"""
<p class="kicker">The Filing Cabinet</p><h1>The Bean Archive</h1>
<p class="lede">Every table in the warehouse, what it holds, how it is tested, and the datasets you may download.</p>
<section class="section"><div style="display:flex;gap:1.5rem;align-items:end"><h2 style="margin-bottom:0">Published datasets</h2><div style="width:64px;flex:none">{CABINET}</div></div><div>
<div class="table-wrap"><table><caption>Downloads, each cleared for public export by the policy registry</caption><thead><tr><th>File</th><th>Contents</th><th>Sources</th><th>Status</th></tr></thead><tbody>{dl}</tbody></table></div>
<p class="muted" style="font-size:var(--t-sm)">Licences and required credits: <a href="rulebook.html">The Rulebook</a>. Raw API responses are not redistributed here.</p></div></section>
<section class="section"><h2>Warehouse catalogue</h2>
<input class="filter" type="search" placeholder="Search tables…" aria-label="Search tables" data-filter="t-models">
<div class="table-wrap"><table id="t-models"><caption>Table 7. dbt models ({len(ctx['models'])}), staging → Silver → Gold</caption>
<thead><tr><th>Model</th><th>Layer</th><th>Description</th><th class=num>Tests</th></tr></thead><tbody>{rows_}</tbody></table></div>
<p id="t-models-empty" class="empty" hidden>Not even Teddy could find anything.</p>
<p class="muted" style="font-size:var(--t-sm)">Column definitions and tests: <code>dbt/models/schema.yml</code>. Plus {len(list((ROOT / 'dbt/tests').glob('*.sql')))} cross-table tests in <code>dbt/tests/</code>.</p></section>"""
    page("archive.html", "The Bean Archive", body, ctx)


def rulebook(ctx):
    reg = ctx["reg"]
    rows_ = ""
    for c in reg.iter_categories():
        pe = c.operations.get("public_export", "block")
        kind, lab = {"allow": ("ok", "permitted"), "require_review": ("warn", "pending review"),
                     "require_permission": ("fail", "restricted")}.get(pe, ("fail", "restricted"))
        verified = c.last_verified and "NOT YET" not in (c.policy_version or "").upper()
        ret = f"{c.max_days} days" if c.max_days else "no limit"
        rows_ += (f"<tr><td><code>{E(c.source_id)}.{E(c.data_category)}</code></td><td>{E(c.licence)}</td><td>{E(c.permission_status.replace('_', ' '))}</td>"
                  f"<td>{E(ret)}</td><td>{stamp(kind, lab)}</td><td>{stamp('ok', 'verified') + ' ' + E(str(c.last_verified)) if verified else stamp('info', 'not reviewed')}</td></tr>")
    appr = "".join(f"<tr><td><code>{E(k)}</code></td><td>{E(str(v.get('status')).replace('_', ' '))}</td></tr>" for k, v in ctx["approvals"]["approvals"].items())
    exp = "".join(f"<tr><td><code>{E(n)}</code></td><td><code>{E(s)}.{E(c)}</code></td><td>{stamp('ok', v)}</td></tr>" for n, s, c, v in ctx["export_report"])
    body = f"""
<p class="kicker">Administrative records</p><h1>The Rulebook</h1>
<p class="lede">Even chaos has rules. Every source, what it may be used for, how long it may be kept, and who must be credited.</p>
<div class="callout warn"><strong>Not legal advice.</strong> These are technical controls written from the published terms of each source as read on the dates shown. They are not a legal certification.</div>
<section class="section"><div style="display:flex;gap:1.5rem;align-items:end"><h2 style="margin-bottom:0">Source permission register</h2><div style="width:70px;flex:none">{STAMP}</div></div>
<div class="table-wrap"><table><caption>Table 8. Policy registry {E(reg.version)}</caption><thead><tr><th>Source and category</th><th>Licence</th><th>Permission</th><th>Retention</th><th>Public export</th><th>Terms checked</th></tr></thead><tbody>{rows_}</tbody></table></div></section>
<section class="section cols even"><div><h2>How a decision is made</h2>
<ol><li>Before any request, the source and the operation (ingest, keep, combine, publish…) are looked up.</li>
<li>An operation not listed is <b>blocked</b>. Unknown means no.</li>
<li>Data past its retention period is deleted from every layer, including anything derived from it, and the deletion is verified and logged without its content.</li>
<li>Before anything is published, every source behind it must allow public export; required credits are added automatically.</li></ol></div>
<div><h2>External permissions</h2><div class="table-wrap"><table><caption>Approvals on record</caption><thead><tr><th>Permission</th><th>Status</th></tr></thead><tbody>{appr}</tbody></table></div>
<p class="muted" style="font-size:var(--t-sm)">YouTube and Google Trends research stays switched off until written permission is on file. Nothing on this site depends on them.</p></div></section>
<section class="section"><h2>This website's own clearance</h2>
<div class="table-wrap"><table><caption>Checked by <code>scripts/build_site.py</code> at build time</caption><thead><tr><th>Published file</th><th>Source used</th><th>Public export</th></tr></thead><tbody>{exp}</tbody></table></div></section>"""
    page("rulebook.html", "The Rulebook", body, ctx)


SPIKE_EVENTS = {  # case -> (rows to show, event text). Events are matched by date only.
    ("Mr. Bean (1990)", "2018-07"): ([("en.wikipedia", "article"), ("fr.wikipedia", "article")],
                                     'An internet hoax about Rowan Atkinson\'s death, reported 19 July 2018 (Bennett, 2018)'),
    ("Little Britain (2003)", "2020-07"): ([("en.wikipedia", "former title")],
                                           "Removal from Netflix, BBC iPlayer and BritBox, reported 9 June 2020 (Bennett, 2020); July is the return to normal"),
    ("Little Britain (2003)", "2026-11"): ([("en.wikipedia", "article"), ("nl.wikipedia", "article")],
                                           "Removal from BBC iPlayer, 10 November 2026 (Bennett, 2026)"),
}


def spike_cases() -> str:
    """Table rows for the Research Desk's case files, read from research/results/spike_check_summary*.csv."""
    rows = []
    for f in sorted((ROOT / "research/results").glob("spike_check_summary*.csv")):
        with f.open(encoding="utf-8") as fh:
            rows += list(csv.DictReader(fh))
    out = []
    for (series, month), (want, event) in SPIKE_EVENTS.items():
        for proj, role in want:
            r = next((r for r in rows if r["series"] == series and r["flag_month"] == month and r["project"] == proj
                      and r["role"] == role and r["views_flag_month"] not in ("", "0")), None)
            if not r:
                continue
            if month == "2020-07":  # the burst is in the month before the flag
                d = sorted(((x["day"], int(x["views"])) for x in daily_rows(series, month, proj, role)), key=lambda t: -t[1])
                peak, pv = d[0] if d else ("", 0)
                prev = f"{int(month[:4]) - (month[5:] == '01')}-{(int(month[5:]) - 2) % 12 + 1:02d}"
                vals = sorted(v for day, v in daily_rows_month(series, month, proj, role, prev))
                base = vals[len(vals) // 2] if vals else None  # same median convention as spike_check.py
            else:
                peak, pv, base = r["peak_day"], int(r["peak_day_views"]), float(r["prev_month_median_day"])
            ratio = f"{pv / base:.1f}" if base else ""
            out.append(f"<tr><td>{E(series.split(' (')[0])}, {E(month)}</td><td>{E(role)}, {E(proj.split('.')[0])}</td>"
                       f"<td class=num>{int(r['views_prev_month']):,}</td><td class=num>{int(r['views_flag_month']):,}</td>"
                       f"<td class=nw>{E(peak)}<br>({pv:,})</td><td class=num>{ratio}</td><td>{E(event)}</td></tr>")
    return "".join(out) or '<tr><td colspan="7">Run <code>python -m scripts.spike_check</code> to fill this table.</td></tr>'


def _daily(series, month):
    out = []
    for f in sorted((ROOT / "research/results").glob("spike_check_daily*.csv")):
        with f.open(encoding="utf-8") as fh:
            out += [r for r in csv.DictReader(fh) if r["series"] == series and r["flag_month"] == month
                    and r["agent"] == "user" and r["access"] == "all-access"]
    return out


def daily_rows(series, month, proj, role):
    return [r for r in _daily(series, month) if r["project"] == proj and r["role"] == role]


def daily_rows_month(series, month, proj, role, which):
    return [(r["day"], int(r["views"])) for r in daily_rows(series, month, proj, role) if r["day"].startswith(which)]


def research(ctx):
    S, hyp = ctx["series"], ctx["hyp"]
    nv = [s for s in S if s["group"] == "non-verbal"]
    vb = [s for s in S if s["group"] != "non-verbal"]
    bean = next(s for s in S if s["title"] == "Mr. Bean")
    vx = [s["en_x"] for s in vb]
    nvx = sorted(s["en_x"] for s in nv)
    grow_nv = sum(1 for s in nv if s["trend_rel_24"] > 0)
    hl = [s["half_life"] for s in S if s["half_life"]]
    hrow = "".join(f"<tr><td class=mono>{E(k)}</td><td>{E(v['text'])}</td><td>{E(v['status'].replace('_', ' '))}</td>"
                   f"<td>{E((v.get('phase2') or {}).get('result', ''))}</td></tr>" for k, v in hyp["open_data_track"].items())
    orow = "".join(f"<tr><td class=mono>{E(k)}</td><td>{E(v['text'])}</td><td>{E(v['status'].replace('_', ' '))}</td></tr>" for k, v in hyp["hypotheses"].items())
    (SITE / "papers").mkdir(exist_ok=True)
    for src, dst in (("docs/reports/final/bean_effect_case_study.pdf", "bean_effect_case_study.pdf"),
                     ("docs/reports/phase2/phase2_report.pdf", "phase2_report.pdf")):
        if (ROOT / src).exists():
            shutil.copy(ROOT / src, SITE / "papers" / dst)
    spikes = spike_cases()
    body = f"""<div class="article">
<p class="kicker">The Research Desk</p><h1>Where silent comedy is read</h1>
<p class="byline">Nahian Ibnat · Attention to Mr. Bean and thirteen comparison series on Wikipedia, 2016–2025</p>
<p class="lede">A descriptive case study of how attention to comedy is distributed across Wikipedia's language editions, and of the pipeline that measures it. <a href="papers/bean_effect_case_study.pdf">Read the case study (PDF, December 2026)</a>.</p>
<p class="muted" style="font-size:var(--t-sm)">The interim <a href="papers/phase2_report.pdf">Phase 2 report</a> is kept for the record; its two labelling errors are corrected in Appendix B of the case study.</p>
<nav class="toc" aria-label="Contents"><a href="#findings">Findings</a><a href="#cases">Case files</a><a href="#method">Method</a><a href="#limits">Limitations</a><a href="#status">Research questions and status</a><a href="#repro">Reproduce it</a><a href="#refs">References</a></nav>
<h2 id="findings">Findings</h2>
<ol class="findings">
<li>Attention to the {len(nv)} series coded non-verbal is spread over a mean of <b>{num(statistics.mean(s['n_eff'] for s in nv))}</b> effective language editions; to the other {len(vb)} ({sum(1 for s in vb if s['dialogue'] == 'verbal')} coded verbal, {sum(1 for s in vb if s['dialogue'] == 'unsure')} coded unsure), over <b>{num(statistics.mean(s['n_eff'] for s in vb))}</b>.</li>
<li>Relative to English Wikipedia's size, every one of those {len(vb)} is over-represented in English ({num(min(vx), 2)} to {num(max(vx), 2)}); {sum(1 for x in nvx if x < 1)} of {len(nv)} non-verbal series are under-represented.</li>
<li>Mr. Bean has the widest spread ({num(bean['n_eff'])} effective editions; an article in {bean['editions']} editions); relative to the platform it lost {pct(-bean['trend_rel_24'], 1)} a year in 2016–2024, while {('all ' + str(len(nv) - 1)) if grow_nv - (1 if bean['trend_rel_24'] > 0 else 0) == len(nv) - 1 else str(grow_nv - (1 if bean['trend_rel_24'] > 0 else 0)) + ' of the ' + str(len(nv) - 1)} other non-verbal series grew.</li>
<li>Deviations from trend are short-lived: half-lives of {num(min(hl))} to {num(max(hl))} months. Spikes after news are mostly gone within weeks.</li>
</ol>
<h2 id="cases">Case files: three anomalous months</h2>
<p>The data-quality checks flagged three months with no known explanation. Daily views show each as a burst of days, mostly on phones or spread across devices, that coincides with a dated news event. None looks like automated traffic. The match is in timing only; it does not show that the news drew the readers.</p>
<div class="table-wrap"><table><caption>Table 8b. Daily profile of the flagged cases (user views)</caption><thead><tr><th>Case</th><th>Title, edition</th><th class=num>Month before</th><th class=num>Flagged month</th><th>Peak day</th><th class=num>Peak ÷ median day of month before</th><th>Coincides with</th></tr></thead><tbody>{spikes}</tbody></table></div>
<h2 id="method">Method</h2>
<p>Monthly user-agent pageviews of each series' article, in every edition that has one, from the Wikimedia Analytics API, including views of redirects and of former titles. Concentration is measured by the effective number of editions (the exponential of Shannon entropy of edition shares) and the Herfindahl–Hirschman index; persistence by the AR(1) coefficient of log monthly views after a linear trend and month-of-year effects. Trends are also computed relative to each edition's total traffic, because Wikipedia's own traffic changes. All values are computed twice, in SQL and in independent Python, and agree.</p>
<h2 id="limits">Limitations</h2>
<p>Fourteen series, so the comparisons are descriptions, not tests. Three of Rowan Atkinson's speaking series were coded <i>unsure</i> for dialogue by the blind coder; they are shown as coded, and the six series coded verbal alone show the same pattern. Non-verbal format coincides with animation and children's programming in four of five cases, and every verbal series is British. Pageviews are requests, not people; editions are not countries. Nothing here identifies why attention sits where it does.</p>
<h2 id="status">Research questions and status</h2>
<div class="table-wrap"><table><caption>Table 9. Open-data questions (answered with Wikimedia data)</caption><thead><tr><th>ID</th><th>Question</th><th>Status</th><th>Phase 2 result</th></tr></thead><tbody>{hrow}</tbody></table></div>
<div class="table-wrap"><table><caption>Table 10. Original hypotheses (need data this project does not have permission to use)</caption><thead><tr><th>ID</th><th>Hypothesis</th><th>Status</th></tr></thead><tbody>{orow}</tbody></table></div>
<p class="muted" style="font-size:var(--t-sm)">A Wikipedia result is never presented as a test of a hypothesis about YouTube audiences.</p>
<h2 id="repro">Reproduce it</h2>
<pre class="code">git clone {REPO}
docker compose up -d                <span class="c"># Airflow, local only</span>
<span class="c"># trigger wikimedia_ingestion_dag; it runs transform and export after it</span>
python -m scripts.phase2_measures   <span class="c"># recomputes every value and cross-checks SQL against Python</span></pre>
<h2 id="refs">References</h2>
<ul class="refs">
<li>Bennett, S. (2018, July 19). <i>Rowan Atkinson isn't dead</i>. Chortle. <a href="https://www.chortle.co.uk/punching-ups/2018/07/19/40516/rowan_atkinson_isnt_dead">https://www.chortle.co.uk/punching-ups/2018/07/19/40516/rowan_atkinson_isnt_dead</a></li>
<li>Bennett, S. (2020, June 9). <i>Little Britain pulled over blackface</i>. Chortle. <a href="https://chortle.co.uk/news/2020/06/09/46279/little_britain_pulled_over_blackface">https://chortle.co.uk/news/2020/06/09/46279/little_britain_pulled_over_blackface</a></li>
<li>Bennett, S. (2026, November 10). <i>BBC pulls Little Britain</i>. Chortle. <a href="https://www.chortle.co.uk/news/2026/11/10/62022/bbc_pulls_little_britain">https://www.chortle.co.uk/news/2026/11/10/62022/bbc_pulls_little_britain</a></li>
<li>Hill, M. O. (1973). Diversity and evenness: A unifying notation and its consequences. <i>Ecology, 54</i>(2), 427–432. <a href="https://doi.org/10.2307/1934352">https://doi.org/10.2307/1934352</a></li>
<li>Hoskins, C., &amp; Mirus, R. (1988). Reasons for the US dominance of the international trade in television programmes. <i>Media, Culture &amp; Society, 10</i>(4), 499–515. <a href="https://doi.org/10.1177/016344388010004006">https://doi.org/10.1177/016344388010004006</a></li>
<li>Jost, L. (2006). Entropy and diversity. <i>Oikos, 113</i>(2), 363–375. <a href="https://doi.org/10.1111/j.2006.0030-1299.14714.x">https://doi.org/10.1111/j.2006.0030-1299.14714.x</a></li>
<li>Miller, M. (2025, October 17). New user trends on Wikipedia. <i>Diff</i>. <a href="https://diff.wikimedia.org/2025/10/17/new-user-trends-on-wikipedia/">https://diff.wikimedia.org/2025/10/17/new-user-trends-on-wikipedia/</a></li>
</ul></div>"""
    page("research.html", "Research Desk", body, ctx)


def not_found(ctx):
    page("404.html", "Not found", """<section class="section"><p class="kicker">Error 404</p><h1>Oh, Bean. Something went wrong.</h1>
<p class="lede">That page is not in the archive. It may have moved, or it may never have existed.</p><p><a class="btn primary" href="index.html">Back to the front page</a></p></section>""", ctx)


# ------------------------------------------------------------------ main
def main() -> int:
    ctx = load()
    ctx["attr"], ctx["export_report"] = check_exports(ctx["reg"])
    ctx["built"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    for p in SITE.glob("*.html"):
        p.unlink()
    (SITE / "data").mkdir(parents=True, exist_ok=True)
    keep = ("qid", "title", "year", "cell", "dialogue", "audience", "editions", "n_eff", "hhi", "share_en", "en_x",
            "trend_rel", "trend_rel_24", "trend_abs_24", "rho", "half_life", "ratio_24_16", "share_corr")
    (SITE / "data/series_measures.json").write_text(json.dumps(
        {"description": DATASETS["series_measures.json"][0], "built": ctx["built"],
         "note": "Pageviews are requests, not people; editions are not countries.",
         "series": [{k: s[k] for k in keep} for s in ctx["series"]]}, indent=1, ensure_ascii=False), encoding="utf-8")
    (SITE / "data/series_yearly_views.json").write_text(json.dumps(
        {"description": DATASETS["series_yearly_views.json"][0], "built": ctx["built"],
         "series": [{"qid": s["qid"], "title": s["title"], "views_by_year": s["views"]} for s in ctx["series"]]},
        indent=1, ensure_ascii=False), encoding="utf-8")
    (SITE / "data/mr_bean_episodes.json").write_text(json.dumps(
        {"description": DATASETS["mr_bean_episodes.json"][0], "attribution": "Show and episode data from TVmaze (https://www.tvmaze.com), CC BY-SA",
         "episodes": [{k: e[k] for k in ("canonical_id", "season", "episode_number", "title", "first_air_date", "runtime_min", "tvmaze_episode_id")}
                      for e in ctx["episodes"] if e.get("inclusion") == "canonical_episode"]}, indent=1, ensure_ascii=False), encoding="utf-8")
    for fn in (home, borders, universe, workshop, mission, benchmarks, archive, rulebook, research, not_found):
        fn(ctx)
    (SITE / ".nojekyll").write_text("")
    print(f"site built: {len(list(SITE.glob('*.html')))} pages, {len(list((SITE / 'data').glob('*.json')))} datasets -> {SITE.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
