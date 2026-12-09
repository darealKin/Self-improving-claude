#!/usr/bin/env python3
"""Measure the correction detector on tests/data/friction_eval.jsonl.

  python3 scripts/eval_friction.py              precision / recall / F1 + mistakes
  python3 scripts/eval_friction.py --personal   same, on YOUR labeled messages (from /evolve:learn)
"""
from __future__ import annotations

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

DATA = Path(__file__).resolve().parents[1] / "tests" / "data" / "friction_eval.jsonl"


def evaluate(path: Path = DATA) -> dict:
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    tp = fp = fn = tn = 0
    false_alarms, missed = [], []
    for r in rows:
        got = core.detect_friction(r["text"]) is not None
        if got and r["friction"]:
            tp += 1
        elif got:
            fp += 1
            false_alarms.append(r["text"])
        elif r["friction"]:
            fn += 1
            missed.append(r["text"])
        else:
            tn += 1
    p = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * rc / (p + rc) if p + rc else 0.0
    return {"n": len(rows), "precision": round(p, 3), "recall": round(rc, 3), "f1": round(f1, 3),
            "false_alarms": false_alarms, "missed": missed}


if __name__ == "__main__":
    src = core.personal_eval_path() if "--personal" in sys.argv else DATA
    if not src.exists():
        print("no personal labels yet: run /evolve:learn a few times first")
        sys.exit(0)
    r = evaluate(src)
    print(f"n={r['n']}  precision={r['precision']}  recall={r['recall']}  f1={r['f1']}")
    print("false alarms:", *r["false_alarms"], sep="\n  ")
    print("missed:", *r["missed"], sep="\n  ")
