"""Draw every chart in the RSNA knee series in one shared style.

Run from the repo root:  python3 scripts/charts/make_rsna_charts.py
Writes SVG files to public/images/rsna-knee/charts/. The site inlines them into
the posts (see the rehype plugin in astro.config.mjs), so every colour below is a
CSS variable from src/styles/global.css with a light-theme fallback. Charts then
follow the site's light and dark themes and use the site's font.

Colour roles, the same in every chart of the series:
  --c-mine     my own work and measurements (pen blue)
  --c-field    other teams and public notebooks (rust)
  --c-alt      a third group when a chart needs one (violet)
  --c-neutral  context that is not the point of the chart (grey-green)
  --marker     highlighter: the one result per chart that matters
"""
import datetime as dt
import json
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "public/images/rsna-knee/charts"
DATA = json.loads((Path(__file__).parent / "rsna_data.json").read_text())

C = {
    "ink": "var(--ink,#17322c)",
    "muted": "var(--graphite,#4f5f59)",
    "rule": "var(--grid-strong,#bfcbbd)",
    "surface": "var(--paper,#eef1ec)",
    "mine": "var(--c-mine,#2450a6)",
    "field": "var(--c-field,#c4501b)",
    "alt": "var(--c-alt,#7b4fb0)",
    "neutral": "var(--c-neutral,#7a8781)",
    "marker": "var(--marker,#f4d35e)",
}
W = 680
FONT = "font-family:var(--display,'IBM Plex Sans',system-ui,sans-serif)"


SCALE = 1.1  # all chart text, so it reads close to the post's own small text


def tw(text, size):
    """Rough rendered width of IBM Plex Sans text."""
    return len(text) * size * SCALE * 0.54


def t(x, y, text, size=12, fill="muted", weight=400, anchor="start", extra=""):
    size = round(size * SCALE, 1)
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" '
            f'style="fill:{C[fill]};font-size:{size}px;font-weight:{weight};{extra}">{escape(text)}</text>')


def line(x1, y1, x2, y2, stroke="rule", width=1, dash=None):
    d = f";stroke-dasharray:{dash}" if dash else ""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'style="stroke:{C[stroke]};stroke-width:{width}{d}"/>')


def dot(x, y, fill, tip, r=4.5, shape="circle"):
    """A data point with a 2px surface ring, a bigger invisible hit area and a tooltip."""
    if shape == "x":
        s = 4
        mark = (f'<path d="M{x-s:.1f},{y-s:.1f}L{x+s:.1f},{y+s:.1f}M{x-s:.1f},{y+s:.1f}L{x+s:.1f},{y-s:.1f}" '
                f'style="stroke:{C[fill]};stroke-width:2;stroke-linecap:round"/>')
    else:
        mark = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="fill:{C[fill]};stroke:{C["surface"]};stroke-width:2"/>'
    return (f'<g class="mark"><title>{escape(tip)}</title>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="10" style="fill:transparent"/>{mark}</g>')


def hbar(x0, x1, y, h, fill, tip):
    """Horizontal bar anchored at x0 with a 4px rounded end at the data value."""
    r = min(4, (x1 - x0) / 2, h / 2)
    d = (f"M{x0:.1f},{y:.1f}H{x1-r:.1f}Q{x1:.1f},{y:.1f} {x1:.1f},{y+r:.1f}"
         f"V{y+h-r:.1f}Q{x1:.1f},{y+h:.1f} {x1-r:.1f},{y+h:.1f}H{x0:.1f}Z")
    return f'<g class="mark"><title>{escape(tip)}</title><path d="{d}" style="fill:{C[fill]}"/></g>'


def highlight(x, y, text, size=12.5, weight=600, anchor="start"):
    """Text on a highlighter stripe, as used for the one result that matters."""
    w = tw(text, size) + 10
    left = x - 5 if anchor == "start" else x - w + 5
    size = round(size * SCALE, 1)
    return (f'<rect x="{left:.1f}" y="{y-size+1:.1f}" width="{w:.1f}" height="{size+6:.1f}" rx="2" '
            f'style="fill:{C["marker"]}"/>'
            f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" '
            f'style="fill:var(--marker-ink,#17322c);font-size:{size}px;font-weight:{weight}">{escape(text)}</text>')


def legend(x, y, items, max_w=W - 40):
    """Swatch and label items in rows. items: (kind, colour, label); kind is dot, bar, line, dash or x."""
    out, cx, cy = [], x, y
    for kind, col, label in items:
        w = 22 + tw(label, 12) + 22
        if cx + w > x + max_w and cx > x:
            cx, cy = x, cy + 20
        if kind == "dot":
            out.append(f'<circle cx="{cx+6}" cy="{cy-4}" r="4.5" style="fill:{C[col]}"/>')
        elif kind == "x":
            out.append(f'<path d="M{cx+2},{cy-8}l8,8m-8,0l8,-8" style="stroke:{C[col]};stroke-width:2;stroke-linecap:round"/>')
        elif kind == "bar":
            out.append(f'<rect x="{cx}" y="{cy-10}" width="12" height="12" rx="2" style="fill:{C[col]}"/>')
        else:
            dash = ";stroke-dasharray:5 4" if kind == "dash" else ""
            out.append(f'<line x1="{cx-2}" y1="{cy-4}" x2="{cx+14}" y2="{cy-4}" style="stroke:{C[col]};stroke-width:2{dash}"/>')
        out.append(t(cx + 20, cy, label, 12, "ink"))
        cx += w
    return "".join(out), cy


def svg(name, title, subtitle, body, height, label):
    head = t(20, 30, title, 16, "ink", 600) + t(20, 50, subtitle, 12.5, "muted")
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" role="img" '
           f'aria-label="{escape(label)}" class="chart-svg" style="{FONT};font-variant-numeric:tabular-nums">'
           f'<title>{escape(title)}</title>{head}{body}</svg>\n')
    (OUT / f"{name}.svg").write_text(doc)
    print("wrote", name)


def ticks_x(scale, values, y_top, y_bot, fmt):
    out = []
    for v in values:
        x = scale(v)
        out.append(line(x, y_top, x, y_bot, dash="2 4"))
        out.append(t(x, y_bot + 16, fmt(v), 11.5, anchor="middle"))
    return "".join(out)


def ticks_y(scale, values, x_left, x_right, fmt):
    out = []
    for v in values:
        y = scale(v)
        out.append(line(x_left, y, x_right, y, dash="2 4"))
        out.append(t(x_left - 8, y + 4, fmt(v), 11.5, anchor="end"))
    return "".join(out)


def bar_chart(name, title, subtitle, rows, domain, ticks, fmt, label_w, notes="", legend_items=None,
              refs=(), row_h=26, label=""):
    """rows: (label, value, colour, value_text, tooltip, highlight?)."""
    top = 72
    body = []
    if legend_items:
        lg, ly = legend(20, top, legend_items)
        body.append(lg)
        top = ly + 22
    if refs:
        top += 20
    x0, x1 = 20 + label_w, W - 80
    sx = lambda v: x0 + (v - domain[0]) / (domain[1] - domain[0]) * (x1 - x0)
    plot_bot = top + len(rows) * row_h
    body.append(ticks_x(sx, ticks, top - 6, plot_bot + 4, fmt))
    for v, text, where in refs:
        x = sx(v)
        body.append(line(x, top - 6, x, plot_bot + 4, "ink", 1.2, "5 4"))
        body.append(t(x + (5 if where == "right" else -5), top - 12, text, 11.5, "ink", 500,
                      "start" if where == "right" else "end"))
    for i, (lab, v, col, vt, tip, hi) in enumerate(rows):
        y = top + i * row_h
        bh = row_h - 8
        body.append(t(x0 - 10, y + bh / 2 + 4.5, lab, 12.5, "ink", 400, "end"))
        body.append(hbar(sx(domain[0]), sx(v), y, bh, col, tip))
        if hi:
            body.append(highlight(sx(v) + 10, y + bh / 2 + 4.5, vt, 12))
        else:
            body.append(t(sx(v) + 6, y + bh / 2 + 4.5, vt, 12, "ink", 500))
    body.append(line(x0, top - 6, x0, plot_bot + 4, "muted", 1))
    body.append(notes)
    svg(name, title, subtitle, "".join(body), plot_bot + 32, label)


# ---------------------------------------------------------------- Post 02
def eda_planes():
    rows = [("Sagittal (side)", 9864), ("Coronal (front)", 8609), ("Axial (top-down)", 5898)]
    total = sum(v for _, v in rows)
    bar_chart(
        "eda_planes", "Training series by plane",
        "24,371 series in 4,407 studies. Every study has all three planes.",
        [(l, v, "mine", f"{v:,} ({v/total:.1%})", f"{l}: {v:,} series, {v/total:.1%} of all", False) for l, v in rows],
        (0, 11000), [0, 2500, 5000, 7500, 10000], lambda v: f"{v:,}", 130, row_h=34,
        label="Bar chart of training series by plane: sagittal 9,864, coronal 8,609, axial 5,898.")


def eda_gold_rates():
    pos = {"Effusion": 35, "Synovitis": 27, "Medial meniscus": 26, "ACL": 24, "Lateral meniscus": 23,
           "PF OA": 21, "Contusion": 19, "Fracture": 18, "Medial OA": 15, "Baker's cyst": 12,
           "Lateral OA": 11, "MCL": 9}
    rows = [(k, v / 58, "mine", f"{v} of 58 ({v/58:.0%})", f"{k}: present in {v} of the 58 expert exams", k == "ACL")
            for k, v in pos.items()]
    bar_chart(
        "eda_gold_rates", "How often each finding is present in the 58 expert exams",
        "Share of the 58 expert-labelled training studies with the finding. ACL at 41% is about twice the report rate.",
        rows, (0, 1), [0, 0.25, 0.5, 0.75, 1], lambda v: f"{v:.0%}", 130,
        label="Bar chart of the positive rate of each finding in the 58 expert exams, from effusion at 60% to MCL at 16%.")


# ---------------------------------------------------------------- Post 03
def gf_v0_per_label():
    auc = [("Effusion", .903), ("Medial OA", .870), ("Synovitis", .792), ("PF OA", .786), ("Lateral OA", .758),
           ("Fracture", .731), ("Baker's cyst", .696), ("Medial meniscus", .695), ("Lateral meniscus", .665),
           ("ACL", .654), ("Contusion", .628), ("MCL", .560)]
    rows = [(k, v, "mine", f"{v:.3f}", f"{k}: gold AUC {v:.3f} (fold 0, optimistic)", False) for k, v in auc]
    bar_chart(
        "gf_v0_gold58_per_label", "First baseline: AUC per finding on the 58 expert exams",
        "Fold 0 of gf_baseline_v0. These scores are optimistic; the honest out-of-fold macro AUC was 0.592.",
        rows, (0.5, 1.0), [0.5, 0.6, 0.7, 0.8, 0.9, 1.0], lambda v: f"{v:.1f}", 130,
        refs=[(0.728, "macro 0.728 (leaky)", "right"), (0.592, "honest 0.592", "left")],
        label="Bar chart of per-finding AUC for the first baseline, from effusion 0.903 to MCL 0.560.")


# ---------------------------------------------------------------- Post 04
def campaign_timeline():
    subs = DATA["submissions"]
    p = lambda s: dt.datetime.strptime(s, "%Y-%m-%d %H:%M")
    t0, t1 = p("2026-09-28 00:00"), p("2026-10-23 00:00")
    legend_items = [("line", "ink", "My best public score so far"),
                    ("dot", "field", "Contains a public notebook"),
                    ("dot", "mine", "My own models alone"),
                    ("dash", "muted", "1st and 2nd place, 0.969")]
    lg, ly = legend(20, 74, legend_items)
    top, bot, L, R = ly + 40, ly + 40 + 300, 64, W - 30
    sx = lambda d: L + (p(d) - t0).total_seconds() / (t1 - t0).total_seconds() * (R - L)
    sy = lambda v: top + (0.975 - v) / (0.975 - 0.915) * (bot - top)
    body = [lg, ticks_y(sy, [0.92, 0.93, 0.94, 0.95, 0.96, 0.97], L, R, lambda v: f"{v:.2f}")]
    for d in ["2026-09-29", "2026-10-05", "2026-10-11", "2026-10-17", "2026-10-22"]:
        x = sx(d + " 00:00")
        body.append(t(x, bot + 18, dt.date.fromisoformat(d).strftime("%-d %b"), 11.5, anchor="middle"))
    body.append(line(L, bot, R, bot, "muted"))
    body.append(line(L, sy(0.969), R, sy(0.969), "muted", 1.2, "5 4"))
    best, path = 0, []
    for s in subs:
        if s["pub"] > best:
            best = s["pub"]
            x, y = sx(s["t"]), sy(best)
            path.append(f"M{x:.1f},{y:.1f}" if not path else f"H{x:.1f}V{y:.1f}")
    path.append(f"H{sx(subs[-1]['t']):.1f}")
    body.append(f'<path d="{"".join(path)}" style="fill:none;stroke:{C["ink"]};stroke-width:2;stroke-linejoin:round"/>')
    for s in sorted(subs, key=lambda s: s["own"]):
        who = "my own models alone" if s["own"] else "contains a public notebook"
        body.append(dot(sx(s["t"]), sy(s["pub"]), "mine" if s["own"] else "field",
                        f"{p(s['t']).strftime('%-d %b %H:%M')}: public {s['pub']:.3f}, {who}"))
    xe = sx(subs[-1]["t"])
    body.append(highlight(xe - 4, sy(0.958) - 18, "final 0.958 public", 12, anchor="end"))
    body.append(t(sx("2026-10-12 00:04") + 10, sy(0.939) + 4, "my own best, 0.939", 11.5, "ink", 500))
    body.append(t(L - 50, top - 10, "Public AUC", 11.5))
    svg("campaign_timeline", f"{len(subs)} submissions scoring 0.90 or above, 28 Sep to 22 Oct 2026",
        "Each dot is one public-leaderboard score. Hover a dot for its time and score.",
        "".join(body), bot + 32,
        "Scatter of public leaderboard scores over time with a running-best line, rising from 0.920 to 0.958.")


def gpu_groups():
    rows = [("Agent loop: fold-0 runs and relaunches", 83, 83, "alt"),
            ("Agent loop: full-data members", 50, 100, "alt"),
            ("Hand-run label and recipe rounds r0 to r8", 68, 68, "mine"),
            ("Region specialists, 13 to 17 Oct", 37, 37, "mine"),
            ("Early label A/Bs and relabel checks", 24, 71, "mine")]
    bar_chart(
        "search_loop_all_runs", "Where the rented GPUs went",
        "262 pod launches that trained 359 models, 24 Sep to 16 Oct 2026.",
        [(l, v, c, f"{v} pods, {m} models", f"{l}: {v} pods, {m} models", False) for l, v, m, c in rows],
        (0, 100), [0, 25, 50, 75, 100], lambda v: f"{v}", 270, row_h=32,
        legend_items=[("bar", "alt", "Launched by the automated loop (133)"),
                      ("bar", "mine", "Launched by my scripts or by hand (129)")],
        label="Bar chart of GPU pod launches by group; the automated loop launched 133 of 262.")


# ---------------------------------------------------------------- Post 05
def public_vs_private():
    teams = [("1st", .969, .960), ("2nd", .969, .960), ("3rd", .968, .959), ("4th", .967, .958),
             ("5th", .969, .958), ("7th", .970, .957), ("14th", .968, .956)]
    lg, ly = legend(20, 74, [("dot", "field", "Top teams"), ("dot", "mine", "Public 0.958 notebooks and my finals"),
                             ("dash", "muted", "Medal lines (private)")])
    top, bot = ly + 26, ly + 26 + 320
    xa, xb = 200, 470
    sy = lambda v: top + (0.973 - v) / (0.973 - 0.938) * (bot - top)
    body = [lg, ticks_y(sy, [0.94, 0.95, 0.96, 0.97], 70, W - 30, lambda v: f"{v:.2f}")]
    for v, name in [(0.954, "gold"), (0.943, "silver"), (0.942, "bronze")]:
        body.append(line(xa - 40, sy(v), xb + 30, sy(v), "muted", 1, "5 4"))
    body.append(t(xa - 48, sy(0.954) + 4, "gold 0.954", 11.5, "muted", 400, "end"))
    body.append(t(xa - 48, sy(0.9425) + 4, "silver 0.943, bronze 0.942", 11.5, "muted", 400, "end"))
    for n, a, b in teams:
        body.append(line(xa, sy(a), xb, sy(b), "field", 1.5))
    for n, a, b in teams:
        body.append(dot(xa, sy(a), "field", f"{n} place: public {a:.3f}, private {b:.3f}"))
        body.append(dot(xb, sy(b), "field", f"{n} place: public {a:.3f}, private {b:.3f}"))
    # The seven finishes sit 0.001 apart, too close to label one by one: bracket them.
    yt, yb = sy(0.960), sy(0.956)
    body.append(f'<path d="M{xb+12},{yt:.1f}h5V{yb:.1f}h-5" style="fill:none;stroke:{C["ink"]};stroke-width:1"/>')
    body.append(t(xb + 24, (yt + yb) / 2 - 3, "1st to 14th place", 12, "ink", 500))
    body.append(t(xb + 24, (yt + yb) / 2 + 13, "0.956 to 0.960 private", 12, "muted"))
    body.append(line(xa, sy(.958), xb, sy(.9415), "mine", 2.5))
    body.append(dot(xa, sy(.958), "mine", "Public 0.958 notebooks: public 0.958", 5.5))
    body.append(dot(xb, sy(.9415), "mine", "Public 0.958 notebooks and my finals: private 0.941 to 0.942", 5.5))
    body.append(highlight(xb + 16, sy(.9415) + 4, "my finals, 0.942 private", 12))
    for x, lab in [(xa, "Public, about 30% of test"), (xb, "Private, about 70%, final")]:
        body.append(t(x, bot + 20, lab, 12, "ink", 500, "middle"))
    svg("public_vs_private", "Public to private: the shared public stack fell furthest",
        "Each line joins one entry's public and private macro AUC.", "".join(body), bot + 36,
        "Slope chart: top teams fell 0.009 to 0.013 from public to private; the public 0.958 stack fell to 0.942.")


def label_ladder():
    rows = [("Keyword rules (mine, Aug)", .640, "mine"), ("Public LLM report labels (mine, Sep)", .870, "mine"),
            ("LLM reads the report only (2nd place)", .899, "neutral"),
            ("Report prompts, best single (9th place)", .907, "neutral"),
            ("LLM reads report and key slices (7th)", .935, "field"),
            ("Agentic LLM reads the images (1st)", .936, "field"),
            ("Agentic image read, all slices (2nd)", .942, "field"),
            ("Image read and model teacher (7th)", .952, "field"),
            ("Image read, fixes and teacher mix (2nd)", .956, "field")]
    bar_chart(
        "label_quality_ladder", "Training-label quality: where the medals were decided",
        "Macro AUC of each training-label set against the 58 expert-labelled studies.",
        [(l, v, c, f"{v:.3f}", f"{l}: label AUC {v:.3f}", l.startswith("Public LLM")) for l, v, c in rows],
        (0.6, 1.0), [0.6, 0.7, 0.8, 0.9, 1.0], lambda v: f"{v:.1f}", 270, row_h=30,
        legend_items=[("bar", "mine", "My labels"), ("bar", "neutral", "Other teams: LLM reads the report"),
                      ("bar", "field", "Other teams: LLM reads the images")],
        label="Bar chart of label quality, from my keyword rules at 0.640 to the 2nd-place image-read labels at 0.956.")


# ---------------------------------------------------------------- Post 06
def search_nodes():
    nodes = DATA["search_nodes"]
    when = lambda n: dt.datetime.fromtimestamp(n["created"])
    done = sorted((n for n in nodes if n["kind"] == "online" and n["status"] == "done"), key=when)
    dreams = sorted((n for n in nodes if n["kind"] == "dream"), key=when)
    failed = [n for n in nodes if n["kind"] == "online" and n["status"] == "failed"]
    groups = [("base", "ink", "Baseline (public recipe)"), ("labels", "field", "Changed the training labels"),
              ("input", "alt", "Changed the input"), ("hparams", "mine", "Changed learning rate, decay or epochs")]
    items = [("line", "ink", "Best trained run so far"), ("dash", "neutral", "Best free blend (dream)")]
    items += [("dot", c, l) for _, c, l in groups] + [("x", "neutral", f"Failed run ({len(failed)})")]
    lg, ly = legend(20, 74, items)
    top, bot, L, R = ly + 40, ly + 40 + 300, 64, W - 30
    t0, t1 = dt.datetime(2026, 9, 24, 6), dt.datetime(2026, 9, 30, 6)
    sx = lambda d: L + (d - t0).total_seconds() / (t1 - t0).total_seconds() * (R - L)
    sy = lambda v: top + (0.943 - v) / (0.943 - 0.913) * (bot - top)
    body = [lg, ticks_y(sy, [0.915, 0.92, 0.925, 0.93, 0.935, 0.94], L, R, lambda v: f"{v:.3f}")]
    for day in range(25, 31):
        d = dt.datetime(2026, 9, day)
        body.append(t(sx(d), bot + 18, d.strftime("%-d %b"), 11.5, anchor="middle"))
    body.append(line(L, bot, R, bot, "muted"))

    def step(seq, colour, dash=None, width=2):
        pts, best = [], 0
        for n in seq:
            best = max(best, n["auc"])
            x, y = sx(when(n)), sy(best)
            pts.append(f"M{x:.1f},{y:.1f}" if not pts else f"H{x:.1f}V{y:.1f}")
        pts.append(f"H{sx(when(seq[-1])) + 6:.1f}")
        d = f";stroke-dasharray:{dash}" if dash else ""
        return f'<path d="{"".join(pts)}" style="fill:none;stroke:{C[colour]};stroke-width:{width}{d}"/>'

    body.append(step(dreams, "neutral", "5 4"))
    body.append(step(done, "ink"))
    for key, colour, label in groups:
        for n in (n for n in done if n["group"] == key):
            body.append(dot(sx(when(n)), sy(n["auc"]), colour,
                            f"{when(n).strftime('%-d %b %H:%M')}: fold-0 AUC {n['auc']:.3f}, {label.lower()}"))
    for n in failed:
        body.append(dot(sx(when(n)), sy(0.9165), "neutral", f"{when(n).strftime('%-d %b %H:%M')}: run failed", shape="x"))
    sub = next(n for n in done if n["lb"])
    xs, ys = sx(when(sub)), sy(sub["auc"])
    body.append(line(xs, ys - 8, xs - 30, sy(0.9405) + 4, "ink", 1))
    body.append(highlight(xs - 30, sy(0.9405), f"submitted: fold-0 {sub['auc']:.3f}, public {sub['lb']:.3f}", 12, anchor="end"))
    body.append(t(L - 50, top - 10, "Fold-0 AUC", 11.5))
    svg("search_loop_nodes", f"The search loop: {len(done) + len(failed)} training runs and {len(dreams)} dreams, 24 to 30 Sep",
        "Fold-0 macro AUC on 870 studies. Hover a point for its time, score and what it changed.",
        "".join(body), bot + 32,
        "Scatter of the search loop's training runs over six days with running-best lines for runs and blends.")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (eda_planes, eda_gold_rates, gf_v0_per_label, campaign_timeline, gpu_groups,
              public_vs_private, label_ladder, search_nodes):
        f()
