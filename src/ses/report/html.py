"""A self-contained HTML report: no scripts, no external files, inline SVG charts. It opens offline.

Every number carries its interval, case count and caveats; the findings of the rule engine come first.
"""

from __future__ import annotations

import html
import math
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from ses.check.engine import Finding
from ses.core.cards import load_spec
from ses.score.summary import ALL, Row, Summary, lead_text

CSS = """
:root{--bg:#f6f8fa;--panel:#fff;--ink:#16212c;--ink2:#4f5d6b;--rule:#d5dde4;--accent:#0f7372;--block:#a32d24;
--blocksoft:#f8e3e0;--caveat:#8a5600;--caveatsoft:#faefd9;--info:#2f5f8f;--infosoft:#e3edf7;--s1:#2a78d6;--s2:#c25418;
--s3:#1b9e70;--band:rgba(42,120,214,.14)}
@media (prefers-color-scheme:dark){:root{--bg:#0f161d;--panel:#16202a;--ink:#e5ecf2;--ink2:#a3b2bf;--rule:#2d3b48;
--accent:#46bdb7;--block:#f0948a;--blocksoft:#3a1d1a;--caveat:#e6b25a;--caveatsoft:#33270f;--info:#8fb9e6;
--infosoft:#16283a;--s1:#5c9cf0;--s2:#f08a4b;--s3:#3cc48f;--band:rgba(92,156,240,.18)}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,"Segoe UI",sans-serif}
main{max-width:1040px;margin:0 auto;padding:28px max(16px,env(safe-area-inset-left)) 64px}
h1{font-size:1.6rem;margin:0 0 4px}h2{font-size:1.15rem;margin:32px 0 10px;border-top:2px solid var(--ink);padding-top:10px}
p{max-width:75ch;margin:6px 0}.muted{color:var(--ink2)}code,.n{font-family:Consolas,monospace;font-variant-numeric:tabular-nums}
.lead{font-size:1.08rem}.box{background:var(--panel);border:1px solid var(--rule);padding:12px 14px;overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:.88rem}th,td{text-align:left;vertical-align:top;padding:6px 9px;border-bottom:1px solid var(--rule)}
th{color:var(--ink2);font-weight:600}td.n{text-align:right;white-space:nowrap}
.chip{display:inline-block;padding:0 8px;border-radius:3px;font-size:.8rem;font-weight:600}
.block{background:var(--blocksoft);color:var(--block)}.caveat{background:var(--caveatsoft);color:var(--caveat)}
.info{background:var(--infosoft);color:var(--info)}.over{text-decoration:line-through}
svg{display:block;width:100%;height:auto}.ax{fill:var(--ink2);font:12px system-ui,sans-serif}.grid{stroke:var(--rule)}
.legend{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:.85rem;color:var(--ink2)}
.legend i{display:inline-block;width:16px;border-top:3px solid;vertical-align:middle;margin-right:6px}
details summary{cursor:pointer;color:var(--ink2)}
"""

COLOURS = ["var(--s1)", "var(--s2)", "var(--s3)", "var(--accent)"]


def _e(x: Any) -> str:
    return html.escape(str(x))


def fmt(x: float, digits: int = 4) -> str:
    """A number for people: four significant digits, inf and nan spelled out."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "undefined"
    if isinstance(x, float) and math.isinf(x):
        return "inf (diverged)"
    if x == 0:
        return "0"
    return f"{x:.{digits}g}"


def interval_text(row: Row) -> str:
    iv = row.mean
    if row.n_diverged and row.median_interval is not None:
        m = row.median_interval
        ci = f" (95% BCa {fmt(m.low)} to {fmt(m.high)})" if not math.isnan(m.low) else ""
        return f"median {fmt(row.median)}{ci}; mean undefined, {row.n_diverged} diverged"
    if math.isnan(iv.low):
        return f"{fmt(iv.estimate)} ({iv.note})"
    return f"{fmt(iv.estimate)} (95% BCa {fmt(iv.low)} to {fmt(iv.high)})"


def _nice_ticks(lo: float, hi: float, target: int = 5) -> list[float]:
    """Round tick values (steps of 1, 2, 2.5 or 5 times a power of ten) covering [lo, hi]."""
    span = hi - lo if hi > lo else (abs(hi) or 1.0)
    raw = span / target
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    first = math.floor(lo / step + 1e-9) * step
    ticks = []
    k = 0
    while True:
        v = round(first + k * step, 12)
        ticks.append(v)
        if v >= hi - 1e-12 * span:
            return ticks
        k += 1


def _line_chart(series: Sequence[tuple[str, list[float], list[float], list[float], list[float]]], ylabel: str,
                threshold: float | None = None) -> str:
    """Inline SVG: one line per series with its interval band. Series: (name, x, y, low, high)."""
    pts = [(x, y) for _, xs, ys, _, _ in series for x, y in zip(xs, ys) if math.isfinite(y)]
    highs = [h for _, _, _, _, hs in series for h in hs if math.isfinite(h)]
    if not pts:
        return "<p class='muted'>No finite values to draw.</p>"
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    yticks = _nice_ticks(0.0, max([p[1] for p in pts] + highs + ([threshold] if threshold else [])) or 1.0)
    ymax = yticks[-1]
    W, H, L, R, T, B = 760, 300, 56, 16, 14, 40

    def sx(x: float) -> float:
        return L + (x - x0) / ((x1 - x0) or 1) * (W - L - R)

    def sy(y: float) -> float:
        return T + (1 - y / ymax) * (H - T - B)

    out = [f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='{_e(ylabel)} by lead'>"]
    for v in yticks:
        out.append(f"<line class='grid' x1='{L}' x2='{W - R}' y1='{sy(v):.1f}' y2='{sy(v):.1f}'/>")
        out.append(f"<text class='ax' x='{L - 6}' y='{sy(v) + 4:.1f}' text-anchor='end'>{fmt(v, 3)}</text>")
    xticks = [t for t in _nice_ticks(x0, x1, 6) if x0 <= t <= x1 and float(t).is_integer()]
    for x in sorted({int(x0), *map(int, xticks), int(x1)}):
        out.append(f"<text class='ax' x='{sx(x):.1f}' y='{H - B + 18}' text-anchor='middle'>{x}</text>")
    out.append(f"<text class='ax' x='{(L + W - R) / 2}' y='{H - 6}' text-anchor='middle'>lead</text>")
    if threshold:
        out.append(f"<line x1='{L}' x2='{W - R}' y1='{sy(threshold):.1f}' y2='{sy(threshold):.1f}' "
                   f"style='stroke:var(--caveat);stroke-dasharray:4 4'/>")
        out.append(f"<text class='ax' x='{W - R}' y='{sy(threshold) - 5:.1f}' text-anchor='end'>valid-time threshold {threshold}</text>")
    for i, (name, xs, ys, lo, hi) in enumerate(series):
        colour = COLOURS[i % len(COLOURS)]
        band = [(x, l, h) for x, l, h in zip(xs, lo, hi) if math.isfinite(l) and math.isfinite(h)]
        if len(band) > 1:
            poly = [f"{sx(x):.1f},{sy(h):.1f}" for x, _, h in band] + [f"{sx(x):.1f},{sy(l):.1f}" for x, l, _ in reversed(band)]
            out.append(f"<polygon points='{' '.join(poly)}' style='fill:var(--band);stroke:none'/>")
        line = [f"{sx(x):.1f},{sy(y):.1f}" for x, y in zip(xs, ys) if math.isfinite(y)]
        out.append(f"<polyline points='{' '.join(line)}' style='fill:none;stroke:{colour};stroke-width:2'/>")
    out.append("</svg>")
    legend = "".join(f"<span><i style='border-color:{COLOURS[i % len(COLOURS)]}'></i>{_e(s[0])}</span>" for i, s in enumerate(series))
    return "".join(out) + f"<div class='legend'>{legend}</div>"


def _strip(values: list[tuple[int, float]], label: str) -> str:
    """Inline SVG: one dot per case, so the spread and the worst cases are visible."""
    finite = [(c, v) for c, v in values if math.isfinite(v)]
    if not finite:
        return ""
    ticks = _nice_ticks(0.0, max(v for _, v in finite) or 1.0)
    vmax = ticks[-1]
    W, H, L, R = 760, 90, 56, 16
    out = [f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='{_e(label)}, one dot per case'>",
           f"<line class='grid' x1='{L}' x2='{W - R}' y1='60' y2='60'/>"]
    for v in ticks:
        x = L + v / vmax * (W - L - R)
        out.append(f"<text class='ax' x='{x:.1f}' y='82' text-anchor='middle'>{fmt(v, 3)}</text>")
    for j, (c, v) in enumerate(finite):
        x = L + v / vmax * (W - L - R)
        y = 18 + (j * 37 % 36)
        out.append(f"<circle cx='{x:.1f}' cy='{y}' r='3.2' style='fill:var(--s1);fill-opacity:.65'><title>case {c}: {fmt(v)}</title></circle>")
    out.append("</svg>")
    return "".join(out)


def render(path: Path, title: str, run: dict, summary: Summary, findings: list[Finding], series_by_lead: dict,
           per_case: list[tuple[int, float]], inputs: list[dict], notes: list[str]) -> Path:
    """Write the report.

    Args:
        path: Output file.
        title: Page title.
        run: The run manifest.
        summary: Output of ``summarise``.
        findings: Rule findings, overrides applied.
        series_by_lead: Predictor to (leads, means, lows, highs) for the primary metric and variable.
        per_case: (case, value) at the primary endpoint for the model.
        inputs: One mapping per input file: role, path, id.
        notes: Extra caveats, such as "uncarded".
    """
    p = summary.primary
    spec = summary.primary_spec
    parts = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
             f"<title>{_e(title)}</title><style>{CSS}</style></head><body><main>",
             f"<h1>{_e(title)}</h1><p class='muted'>Run <code>{_e(run['run_id'])}</code>, {_e(run['start_time'])}, "
             f"SES {_e(run.get('ses_version'))}, code {_e(run.get('git_commit') or 'not a git checkout')}"
             f"{' (uncommitted changes)' if run.get('git_dirty') else ''}.</p>"]
    blocks = sum(f.blocks for f in findings)
    caveats = sum(f.severity == "caveat" and f.overridden is None for f in findings)
    chips = [f"<span class='chip block'>{blocks} block</span>" if blocks else "",
             f"<span class='chip caveat'>{caveats} caveat</span>" if caveats else "",
             *[f"<span class='chip info'>{_e(n)}</span>" for n in notes]]
    parts.append("<p>" + " ".join(c for c in chips if c) + "</p>")
    parts.append("<h2>Primary endpoint</h2>")
    if p is None:
        parts.append(f"<p>No row matches the primary endpoint {_e(spec)}.</p>")
    else:
        var = "the mean over variables" if p.variable == ALL else p.variable
        parts.append(f"<p class='lead'><b>{_e(p.metric)}</b> of {_e(var)} {_e(lead_text(p.lead))}: "
                     f"<b>{_e(interval_text(p))}</b>, over {p.mean.n_cases} cases"
                     f"{f' and {p.mean.n_values} values' if p.mean.n_values != p.mean.n_cases else ''}.</p>")
        for c in summary.comparisons:
            d, s = c.difference, c.skill
            dtext = fmt(d.estimate) + (f" (95% BCa {fmt(d.low)} to {fmt(d.high)})" if not math.isnan(d.low) else f" ({d.note})")
            stext = fmt(s.estimate) + (f" ({fmt(s.low)} to {fmt(s.high)})" if not math.isnan(s.low) else "")
            parts.append(f"<p>Against <b>{_e(c.control)}</b>, paired by case: difference {_e(dtext)}; skill {_e(stext)}. "
                         f"Smallest difference this sample can detect: {_e(fmt(c.smallest_detectable))} (rule S001).</p>")
    for name, rate in summary.fail_rates.items():
        if rate:
            parts.append(f"<p><b>{_e(name)}</b>: {rate:.1%} of blocks diverged; they stay in every denominator (rule S007).</p>")
    parts.append("<h2>Findings</h2>")
    if findings:
        rows = "".join(f"<tr><td><span class='chip {_e(f.severity)}'>{_e(f.severity)}</span></td><td><code>{_e(f.rule)}</code></td>"
                       f"<td class='{'over' if f.overridden else ''}'>{_e(f.message)}</td><td>{_e(f.fix)}"
                       f"{f'<br><b>Overridden:</b> {_e(f.overridden)}' if f.overridden else ''}</td></tr>" for f in findings)
        parts.append(f"<div class='box'><table><tr><th>Severity</th><th>Rule</th><th>Finding</th><th>Fix</th></tr>{rows}</table></div>")
    else:
        parts.append("<p>No rule fired.</p>")
    if series_by_lead and p is not None and len(next(iter(series_by_lead.values()))[0]) > 1:
        parts.append(f"<h2>{_e(p.metric)} by lead</h2><div class='box'>")
        series = [(name, *vals) for name, vals in series_by_lead.items()]
        parts.append(_line_chart(series, p.metric, 0.3 if p.metric == "rel_l2@1" else None))
        parts.append("<p class='muted'>Lines: mean over cases. Bands: 95% BCa interval, resampling whole cases.</p></div>")
    if per_case and p is not None:
        worst = sorted(per_case, key=lambda cv: -cv[1] if math.isfinite(cv[1]) else -math.inf)[:5]
        parts.append(f"<h2>Cases at the primary endpoint</h2><div class='box'>{_strip(per_case, p.metric)}"
                     f"<p class='muted'>Worst cases: " + ", ".join(f"{c} ({fmt(v)})" for c, v in worst) + "</p></div>")
    if summary.valid_times:
        rows = "".join(f"<tr><td>{_e(v.predictor)}</td><td>{_e(v.variable)}</td><td class='n'>{fmt(v.median)}</td>"
                       f"<td class='n'>{fmt(v.q25)} to {fmt(v.q75)}</td><td class='n'>{v.censored:.0%}</td><td class='n'>{v.n}</td></tr>"
                       for v in summary.valid_times)
        parts.append("<h2>Valid time</h2><p class='muted'>First lead where rel_l2@1 exceeds 0.3. A block that never does "
                     f"is counted at the horizon ({summary.valid_times[0].horizon}) and is censored: its true valid time is longer.</p>"
                     f"<div class='box'><table><tr><th>Predictor</th><th>Variable</th><th>Median lead</th><th>Quartiles</th>"
                     f"<th>Censored</th><th>Blocks</th></tr>{rows}</table></div>")
    parts.append("<h2>All summaries</h2>")
    for name in dict.fromkeys(r.predictor for r in summary.rows):
        rows = "".join(f"<tr><td><code>{_e(r.metric)}</code></td><td>{_e(r.variable)}</td><td class='n'>{'all' if r.lead < 0 else r.lead}</td>"
                       f"<td>{_e(interval_text(r))}</td><td class='n'>{fmt(r.median)}</td><td class='n'>{fmt(r.p95)}</td>"
                       f"<td class='n'>{fmt(r.worst)} (case {r.worst_case})</td><td class='n'>{r.mean.n_cases}</td></tr>"
                       for r in summary.rows if r.predictor == name)
        parts.append(f"<details{' open' if name == next(iter(summary.fail_rates)) else ''}><summary>{_e(name)}</summary><div class='box'><table>"
                     f"<tr><th>Metric</th><th>Variable</th><th>Lead</th><th>Mean</th><th>Median</th><th>95th pct.</th><th>Worst</th><th>Cases</th></tr>"
                     f"{rows}</table></div></details>")
    metrics = load_spec("metrics.yaml")["metrics"]
    used = sorted({r.metric for r in summary.rows} | {"valid_time@1" for _ in summary.valid_times})
    parts.append("<h2>Definitions</h2><div class='box'><table><tr><th>Metric id</th><th>Defined in</th></tr>" +
                 "".join(f"<tr><td><code>{_e(m)}</code></td><td>{_e(metrics.get(m, {}).get('defined_in', ''))}</td></tr>" for m in used) +
                 "</table></div><p class='muted'>Reduction order: space, then variable, then lead, then case.</p>")
    rows = "".join(f"<tr><td>{_e(i['role'])}</td><td><code>{_e(i['path'])}</code></td><td><code>{_e(i['id'])}</code></td></tr>" for i in inputs)
    parts.append(f"<h2>Provenance</h2><div class='box'><table><tr><th>Input</th><th>Path</th><th>Content id</th></tr>{rows}</table></div>"
                 f"<p class='muted'>Configuration hash <code>{_e(run['config_hash'])}</code>. The run directory holds the manifest, "
                 f"the per-case score tables and metrics.jsonl.</p>")
    parts.append("</main></body></html>")
    path.write_text("".join(parts), encoding="utf-8", newline="\n")
    return path
