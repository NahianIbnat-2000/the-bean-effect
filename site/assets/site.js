/* The Bean Effect — small, dependency-free chart and interface helpers.
   Every chart reads its numbers from a <script type="application/json"> block
   that scripts/build_site.py writes from committed result files. */
(function () {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const C = { burgundy: "#793C35", olive: "#52613D", green: "#A8B94E", mustard: "#C39B47", teddy: "#795B40", grey: "#8C8577", charcoal: "#292724" };
  window.BEAN_COLOURS = C;

  const el = (tag, attrs = {}, parent) => {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (parent) parent.appendChild(n);
    return n;
  };
  const text = (parent, x, y, s, attrs = {}) => { const t = el("text", { x, y, ...attrs }, parent); t.textContent = s; return t; };
  const data = (id) => JSON.parse(document.getElementById(id).textContent);
  const fmt = (v, d = 1) => (v === null || v === undefined || Number.isNaN(v)) ? "–" : Number(v).toFixed(d);
  const niceTicks = (lo, hi, n = 5) => {
    const span = hi - lo || 1, step0 = span / n, mag = 10 ** Math.floor(Math.log10(step0));
    const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= n) || mag * 10;
    const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(10)); return out;
  };

  // ---------- tooltip ----------
  const tip = document.createElement("div");
  tip.className = "tooltip"; tip.hidden = true; tip.setAttribute("role", "status");
  document.addEventListener("DOMContentLoaded", () => document.body.appendChild(tip));
  const showTip = (evt, html) => { tip.innerHTML = html; tip.hidden = false; const r = evt.target.getBoundingClientRect();
    tip.style.left = Math.min(window.innerWidth - 300, r.right + 8) + "px"; tip.style.top = (r.top - 4) + "px"; };
  const hideTip = () => { tip.hidden = true; };
  const tippable = (node, html) => { node.setAttribute("tabindex", "0"); node.setAttribute("aria-label", html.replace(/<[^>]+>/g, " "));
    node.addEventListener("mouseenter", (e) => showTip(e, html)); node.addEventListener("mouseleave", hideTip);
    node.addEventListener("focus", (e) => showTip(e, html)); node.addEventListener("blur", hideTip); };

  function frame(container, W0, H0, m) {
    // draw at the container's real width, so text keeps its size on any screen
    const W = Math.max(300, Math.round(container.clientWidth || W0));
    const H = Math.round(H0 * Math.max(.8, Math.min(1.05, W / W0)));
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", width: W, height: H });
    container.appendChild(svg);
    return { svg, W, H, m, iw: W - m.l - m.r, ih: H - m.t - m.b, g: el("g", { transform: `translate(${m.l},${m.t})` }, svg) };
  }
  function axes(f, xs, ys, xlab, ylab, xfmt = (v) => v, yfmt = (v) => v) {
    const gx = el("g", { class: "axis grid" }, f.g), gy = el("g", { class: "axis" }, f.g);
    ys.ticks.forEach((v) => { const y = ys.s(v); el("line", { x1: 0, x2: f.iw, y1: y, y2: y, class: "gridline", stroke: "#C8B99D", "stroke-dasharray": "2 3", "stroke-width": .6 }, gx);
      text(gy, -6, y + 3, yfmt(v), { "text-anchor": "end", class: "tick" }); });
    el("line", { x1: 0, x2: f.iw, y1: f.ih, y2: f.ih }, gy);
    const every = xs.ticks.length > 1 && f.iw / xs.ticks.length < 42 ? 2 : 1;
    xs.ticks.forEach((v, i) => { const x = xs.s(v); el("line", { x1: x, x2: x, y1: f.ih, y2: f.ih + 4 }, gy);
      if (i % every === 0) text(gy, x, f.ih + 16, xfmt(v), { "text-anchor": "middle", class: "tick" }); });
    if (xlab) text(f.g, f.iw / 2, f.ih + 34, xlab, { "text-anchor": "middle" });
    if (ylab) text(f.g, -f.m.l + 12, f.ih / 2, ylab, { "text-anchor": "middle", transform: `rotate(-90 ${-f.m.l + 12} ${f.ih / 2})` });
  }
  const scale = (lo, hi, a, b, n = 5) => { const ticks = niceTicks(lo, hi, n); const L = Math.min(lo, ticks[0]), H = Math.max(hi, ticks[ticks.length - 1]);
    return { s: (v) => a + (v - L) / (H - L || 1) * (b - a), ticks, lo: L, hi: H }; };

  // ---------- scatter with direct labels ----------
  window.scatterChart = function (id, cfg) {
    const box = document.getElementById(id), d = data(cfg.data);
    const f = frame(box, 720, 420, { t: 16, r: 64, b: 46, l: 54 });
    f.svg.setAttribute("aria-label", cfg.alt);
    const xs = scale(cfg.xmin ?? Math.min(...d.map((p) => p.x)), cfg.xmax ?? Math.max(...d.map((p) => p.x)), 0, f.iw);
    const ys = scale(cfg.ymin ?? 0, cfg.ymax ?? Math.max(...d.map((p) => p.y)), f.ih, 0);
    axes(f, xs, ys, cfg.xlab, cfg.ylab, cfg.xfmt, cfg.yfmt);
    if (cfg.xref !== undefined) el("line", { x1: xs.s(cfg.xref), x2: xs.s(cfg.xref), y1: 0, y2: f.ih, class: "ref" }, f.g);
    const placed = [];  // label boxes already drawn; a label that would overlap one is left to the tooltip
    const fits = (b) => !placed.some((o) => b.x1 < o.x2 && b.x2 > o.x1 && b.y1 < o.y2 && b.y2 > o.y1);
    d.forEach((p) => {
      const col = cfg.colour(p), x = xs.s(p.x), y = ys.s(p.y);
      const mk = p.group === cfg.squareGroup ? el("rect", { x: x - 5, y: y - 5, width: 10, height: 10, fill: col, stroke: "#FAF6EC" }, f.g)
        : el("circle", { cx: x, cy: y, r: 6, fill: col, stroke: "#FAF6EC" }, f.g);
      tippable(mk, cfg.tip(p));
      const [dx, dy] = (cfg.offsets || {})[p.label] || [9, 4];
      const w = p.label.length * 5.6, lx = dx < 0 ? x + dx - w : x + dx;
      const box = { x1: lx, x2: lx + w, y1: y + dy - 9, y2: y + dy + 2 };
      if (fits(box)) { placed.push(box); text(f.g, x + dx, y + dy, p.label, { class: "lbl", "text-anchor": dx < 0 ? "end" : "start" }); }
    });
  };

  // ---------- multi-line chart with toggles ----------
  window.lineChart = function (id, cfg) {
    const box = document.getElementById(id), d = data(cfg.data);
    const f = frame(box, 720, 380, { t: 16, r: (box.clientWidth || 720) < 520 ? 92 : 130, b: 46, l: 54 });
    f.svg.setAttribute("aria-label", cfg.alt);
    const xsAll = d.series[0].points.map((p) => p.x);
    const xs = scale(Math.min(...xsAll), Math.max(...xsAll), 0, f.iw, 9);
    const vals = d.series.flatMap((s) => s.points.map((p) => p.y));
    const ys = scale(cfg.ymin ?? Math.min(...vals), cfg.ymax ?? Math.max(...vals), f.ih, 0);
    axes(f, xs, ys, cfg.xlab, cfg.ylab, (v) => v, cfg.yfmt);
    if (cfg.yref !== undefined) el("line", { x1: 0, x2: f.iw, y1: ys.s(cfg.yref), y2: ys.s(cfg.yref), class: "ref" }, f.g);
    const layer = el("g", {}, f.g), groups = {}, labels = [];
    d.series.forEach((s) => {
      const g = el("g", {}, layer);
      el("path", { d: s.points.map((p, i) => `${i ? "L" : "M"}${xs.s(p.x)},${ys.s(p.y)}`).join(""), fill: "none", stroke: s.colour, "stroke-width": s.focus ? 2.8 : 1.6 }, g);
      s.points.forEach((p) => tippable(el("circle", { cx: xs.s(p.x), cy: ys.s(p.y), r: 3.2, fill: s.colour }, g), `<b>${s.name}</b><br>${p.x}: ${cfg.yfmt ? cfg.yfmt(p.y) : p.y}`));
      const last = s.points[s.points.length - 1];
      const lab = text(g, f.iw + 6, ys.s(last.y) + 3, s.name, { class: "lbl", fill: s.colour, "font-weight": s.focus ? 700 : 400 });
      labels.push({ lab, y: ys.s(last.y) + 3, g });
      groups[s.name] = g; g.style.display = s.on ? "" : "none";
    });
    // keep end labels of visible series from overlapping
    const relabel = () => {
      const vis = labels.filter((l) => l.g.style.display !== "none").sort((a, b) => a.y - b.y);
      let prev = -Infinity;
      vis.forEach((l) => { const y = Math.max(l.y, prev + 12); l.lab.setAttribute("y", y); prev = y; });
    };
    relabel();
    const bar = document.getElementById(cfg.toggles);
    if (bar) d.series.forEach((s) => {
      const b = document.createElement("button"); b.type = "button"; b.textContent = s.name; b.style.borderLeft = `6px solid ${s.colour}`;
      b.setAttribute("aria-pressed", s.on ? "true" : "false");
      b.addEventListener("click", () => { const on = b.getAttribute("aria-pressed") !== "true"; b.setAttribute("aria-pressed", on); groups[s.name].style.display = on ? "" : "none"; relabel(); });
      bar.appendChild(b);
    });
  };

  // ---------- dot plot: two estimates per row ----------
  window.dotPlot = function (id, cfg) {
    const box = document.getElementById(id), d = data(cfg.data);
    const rowH = 26, narrow = (box.clientWidth || 720) < 520;
    const f = frame(box, 720, d.length * rowH + 60, { t: 10, r: 16, b: 46, l: narrow ? 128 : 190 });
    f.svg.setAttribute("aria-label", cfg.alt);
    const all = d.flatMap((r) => [r.a, r.b]);
    const xs = scale(Math.min(0, ...all), Math.max(...all), 0, f.iw, 8);
    const ys = { s: (i) => i * rowH + rowH / 2, ticks: [] };
    axes(f, xs, { s: () => 0, ticks: [] }, cfg.xlab, null, cfg.xfmt);
    el("line", { x1: xs.s(0), x2: xs.s(0), y1: 0, y2: f.ih, class: "ref" }, f.g);
    d.forEach((r, i) => {
      const y = ys.s(i), col = cfg.colour(r);
      text(f.g, -10, y + 4, r.label, { "text-anchor": "end", fill: col === C.grey ? C.charcoal : col });
      el("line", { x1: xs.s(r.a), x2: xs.s(r.b), y1: y, y2: y, stroke: col, "stroke-width": 1.2, opacity: .6 }, f.g);
      tippable(el("circle", { cx: xs.s(r.b), cy: y, r: 5.5, fill: col }, f.g), `<b>${r.label}</b><br>${cfg.bname}: ${cfg.xfmt(r.b)}`);
      tippable(el("circle", { cx: xs.s(r.a), cy: y, r: 5, fill: "#FAF6EC", stroke: col, "stroke-width": 1.6 }, f.g), `<b>${r.label}</b><br>${cfg.aname}: ${cfg.xfmt(r.a)}`);
    });
  };

  // ---------- simple vertical bars (benchmarks) ----------
  window.barChart = function (id, cfg) {
    const box = document.getElementById(id), d = data(cfg.data);
    const f = frame(box, 720, 300, { t: 16, r: 20, b: 46, l: 54 });
    f.svg.setAttribute("aria-label", cfg.alt);
    const ys = scale(0, Math.max(...d.map((r) => r.parts.reduce((a, p) => a + p.v, 0))), f.ih, 0);
    const bw = f.iw / d.length;
    axes(f, { s: (i) => (i + .5) * bw, ticks: [] }, ys, cfg.xlab, cfg.ylab, null, (v) => v);
    d.forEach((r, i) => {
      let y0 = 0;
      r.parts.forEach((p) => {
        const h = ys.s(0) - ys.s(p.v);
        tippable(el("rect", { x: i * bw + bw * .22, y: ys.s(y0 + p.v), width: bw * .56, height: h, fill: p.colour }, f.g), `<b>${r.label}</b><br>${p.name}: ${fmt(p.v, 2)} s`);
        y0 += p.v;
      });
      text(f.g, (i + .5) * bw, f.ih + 16, r.label, { "text-anchor": "middle", class: "tick" });
    });
  };

  // ---------- interface ----------
  document.addEventListener("DOMContentLoaded", () => {
    const nav = document.querySelector("nav.main"), btn = document.querySelector(".menu-toggle");
    if (btn) btn.addEventListener("click", () => { const open = nav.classList.toggle("open"); btn.setAttribute("aria-expanded", open); });
    // close other dropdowns when one opens; close on Escape
    document.querySelectorAll("nav.main details").forEach((d) => d.addEventListener("toggle", () => {
      if (d.open) document.querySelectorAll("nav.main details").forEach((o) => { if (o !== d) o.open = false; }); }));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") document.querySelectorAll("nav.main details[open]").forEach((d) => { d.open = false; d.querySelector("summary").focus(); }); });
    document.addEventListener("click", (e) => { if (!e.target.closest("nav.main")) document.querySelectorAll("nav.main details[open]").forEach((d) => { d.open = false; }); });

    // table filters: <input data-filter="tableId">
    document.querySelectorAll("input[data-filter]").forEach((inp) => {
      const table = document.getElementById(inp.dataset.filter), empty = document.getElementById(inp.dataset.filter + "-empty");
      inp.addEventListener("input", () => {
        const q = inp.value.trim().toLowerCase(); let shown = 0;
        table.querySelectorAll("tbody tr").forEach((tr) => { const hit = tr.textContent.toLowerCase().includes(q); tr.hidden = !hit; shown += hit; });
        if (empty) empty.hidden = shown > 0;
      });
    });

    // pipeline stages
    const stages = document.querySelectorAll(".pipeline .stage");
    const show = (s) => { stages.forEach((o) => o.classList.toggle("active", o === s));
      document.querySelectorAll(".stage-detail [data-stage]").forEach((p) => { p.hidden = p.dataset.stage !== s.dataset.stage; }); };
    stages.forEach((s) => { s.addEventListener("click", () => show(s)); s.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); show(s); } }); });
    if (stages.length) show(stages[1] || stages[0]);
  });
})();
