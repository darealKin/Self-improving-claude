#!/usr/bin/env python3
"""Render the self-evolve dashboard as ONE self-contained HTML file (no network).

  python3 dashboard.py [--out FILE] [--days N] [--cwd DIR]
"""
from __future__ import annotations

import argparse
import html
import json
import os
import sys
for _s in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252: never crash on ⚠/emoji
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evolve_core as core  # noqa: E402

CSS = """
:root{--surface:#ffffff;--page:#f6f6f4;--text:#191919;--text2:#666666;--grid:#e6e6e6;--series:#257de0;
--good:#0aac23;--bad:#d03b3b;--card-shadow:0 1px 2px rgba(0,0,0,.06)}
@media (prefers-color-scheme:dark){:root{--surface:#191919;--page:#111111;--text:#efefef;--text2:#9c9c9c;
--grid:#2e2e2e;--series:#338ced;--good:#0aac23;--bad:#ef6b6b;--card-shadow:none}}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--text);
font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
main{max-width:1040px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:20px;margin:0 0 2px}.sub{color:var(--text2);margin:0 0 20px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:12px}
.card{background:var(--surface);border-radius:12px;padding:16px;box-shadow:var(--card-shadow)}
.tile .v{font-size:30px;font-weight:650;letter-spacing:-.5px}.tile .l{color:var(--text2)}
.grid2{display:grid;grid-template-columns:1.4fr 1fr;gap:12px;margin-bottom:12px}
@media (max-width:760px){.grid2{grid-template-columns:1fr}}
h2{font-size:14px;margin:0 0 10px}svg text{fill:var(--text2);font-size:11px}
.bar{fill:var(--series)}.bar:hover,.bar.hl{opacity:.8}.gl{stroke:var(--grid)}
table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:6px 4px;border-bottom:1px solid var(--grid)}
th{color:var(--text2);font-weight:500}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
details{margin-top:8px;color:var(--text2)}summary{cursor:pointer}
.tip{position:fixed;pointer-events:none;background:var(--text);color:var(--surface);padding:6px 8px;
border-radius:6px;font-size:12px;opacity:0;transition:opacity .08s}
.badge{display:inline-block;padding:1px 6px;border-radius:6px;font-size:12px;border:1px solid var(--grid)}
.empty{color:var(--text2);padding:24px 0;text-align:center}
"""

JS = """
const tip=document.querySelector('.tip');
document.querySelectorAll('[data-tip]').forEach(el=>{
  const show=e=>{tip.textContent=el.dataset.tip;tip.style.opacity=1;
    const x=(e.clientX??el.getBoundingClientRect().x)+12,y=(e.clientY??el.getBoundingClientRect().y)-28;
    tip.style.left=Math.min(x,innerWidth-tip.offsetWidth-8)+'px';tip.style.top=Math.max(4,y)+'px';el.classList.add('hl')};
  const hide=()=>{tip.style.opacity=0;el.classList.remove('hl')};
  el.addEventListener('mousemove',show);el.addEventListener('focus',show);
  el.addEventListener('mouseleave',hide);el.addEventListener('blur',hide);
});
"""


def esc(x) -> str:
    return html.escape(str(x))


def tile(value, label) -> str:
    return f'<div class="card tile"><div class="v">{esc(value)}</div><div class="l">{esc(label)}</div></div>'


def column_chart(points: list[dict]) -> str:
    """Friction per day: one series, columns, 4px rounded tops, 2px gaps, hover tooltips."""
    if not any(p["count"] for p in points):
        return '<div class="empty">No friction captured in this period 🎉</div>'
    w, h, pad_l, pad_b, pad_t = 600, 180, 28, 22, 8
    top = max(p["count"] for p in points)
    step = max(1, -(-top // 4))
    ymax = step * 4
    bw = (w - pad_l) / len(points)
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Friction events per day">']
    for i in range(5):
        y = pad_t + (h - pad_t - pad_b) * (1 - i / 4)
        out.append(f'<line class="gl" x1="{pad_l}" x2="{w}" y1="{y:.1f}" y2="{y:.1f}"/>'
                   f'<text x="{pad_l - 6}" y="{y + 4:.1f}" text-anchor="end">{step * i}</text>')
    for i, p in enumerate(points):
        bh = (h - pad_t - pad_b) * p["count"] / ymax
        x = pad_l + i * bw + 1
        y = h - pad_b - bh
        if p["count"]:
            r = min(4, bh / 2, (bw - 2) / 2)
            path = (f"M{x:.1f},{h - pad_b} V{y + r:.1f} Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f} "
                    f"H{x + bw - 2 - r:.1f} Q{x + bw - 2:.1f},{y:.1f} {x + bw - 2:.1f},{y + r:.1f} V{h - pad_b} Z")
            out.append(f'<path class="bar" tabindex="0" d="{path}" data-tip="{esc(p["day"])}: {p["count"]} events"/>')
        if i % max(1, len(points) // 7) == 0:
            out.append(f'<text x="{x + (bw - 2) / 2:.1f}" y="{h - 6}" text-anchor="middle">{esc(p["day"][5:])}</text>')
    out.append("</svg>")
    return "".join(out)


def hbar_chart(rows: list[dict], key: str, label_fn=str) -> str:
    """Horizontal bars, one series, direct value labels."""
    if not rows:
        return '<div class="empty">Nothing yet</div>'
    w, rh = 360, 26
    top = max(r["count"] for r in rows)
    lab_w = 120
    out = [f'<svg viewBox="0 0 {w} {rh * len(rows) + 4}" width="100%" role="img" aria-label="Friction by kind">']
    for i, r in enumerate(rows):
        y = i * rh + 4
        bw = max(4, (w - lab_w - 40) * r["count"] / top)
        name = label_fn(r[key])
        out.append(f'<text x="0" y="{y + 15}">{esc(name)}</text>'
                   f'<rect class="bar" tabindex="0" x="{lab_w}" y="{y + 3}" width="{bw:.1f}" height="{rh - 8}" rx="4" '
                   f'data-tip="{esc(name)}: {r["count"]}"/>'
                   f'<text x="{lab_w + bw + 6:.1f}" y="{y + 15}">{r["count"]}</text>')
    out.append("</svg>")
    return "".join(out)


def table(headers: list[str], rows: list[list], numeric: set[int] = frozenset()) -> str:
    th = "".join(f'<th class="{"n" if i in numeric else ""}">{esc(h)}</th>' for i, h in enumerate(headers))
    body = "".join("<tr>" + "".join(f'<td class="{"n" if i in numeric else ""}">{esc(c)}</td>'
                                    for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f"<table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>"


KIND_LABEL = {"correction": "Your corrections", "interrupt": "You interrupted Claude", "tool_error": "Failed commands", "repeated_error": "Repeated errors"}


def render(d: dict) -> str:
    p = d["proposals"]
    tiles = "".join([
        tile(d["friction_total"], f"friction events · last {d['days']} days"),
        tile(p["pending"], "proposals waiting (/evolve:approve)"),
        tile(p["applied"], "learnings applied"),
        tile(len(d["skills"]), "skills tracked"),
        tile(d["critic_avg"] if d["critic_avg"] is not None else "–", f"critic avg ({d['critic_n']} graded)"),
    ])
    day_table = table(["Day", "Events"], [[x["day"], x["count"]] for x in d["per_day"]], {1})
    kind_table = table(["Kind", "Count"], [[KIND_LABEL.get(x["kind"], x["kind"]), x["count"]] for x in d["by_kind"]], {1})
    skills = table(["Skill", "Uses", "Helped", "Didn't help", "Score", ""],
                   [[s["name"], s["uses"], s["helped"], s["hurt"], s["score"], "stale" if s["stale"] else ""]
                    for s in d["skills"]], {1, 2, 3, 4}) if d["skills"] else '<div class="empty">No skills used yet</div>'
    les = d.get("lessons") or []
    lessons = table(["ID", "Lesson", "Times used", "Broken again"],
                    [[x["id"], x["text"][:120], x["cites"], x.get("repeats", 0)] for x in les], {2, 3}) if les else \
        '<div class="empty">No lessons yet</div>'
    if d.get("similar"):
        lessons += f'<p class="sub">{d["similar"]} near-duplicate pair(s): run /evolve:review to merge</p>'
    domains = " ".join(f'<span class="badge">{esc(k)} {v}</span>' for k, v in d["domains"].items()) or "–"
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>self-evolve dashboard</title>
<style>{CSS}</style></head><body><main>
<h1>🧬 self-evolve</h1><p class="sub">v{esc(d['version'])} · generated {esc(d['generated'])} · domains: {domains}</p>
<div class="tiles">{tiles}</div>
<div class="grid2">
 <div class="card"><h2>Friction per day</h2>{column_chart(d['per_day'])}
  <details><summary>Table view</summary>{day_table}</details></div>
 <div class="card"><h2>What kind of friction</h2>
  {hbar_chart(d['by_kind'], 'kind', lambda k: KIND_LABEL.get(k, k))}
  <details><summary>Table view</summary>{kind_table}</details></div>
</div>
<div class="card"><h2>Learned skills (scored automatically)</h2>{skills}</div>
<div class="card"><h2>Lessons (how often Claude cited each)</h2>{lessons}</div>
</main><div class="tip" role="status"></div><script>{JS}</script></body></html>"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(core.global_home() / "dashboard.html"))
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--cwd", default=os.getcwd())
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(core.dashboard_data(a.cwd, a.days)), encoding="utf-8")
    print(json.dumps({"file": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
