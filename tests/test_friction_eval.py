"""Guard rails so detector accuracy can't silently drop.

friction_eval.jsonl was used for tuning; friction_holdout.jsonl was NOT (never tune
on it, or the number stops meaning anything). Add new real examples to eval, not holdout.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import eval_friction  # noqa: E402

DATA = Path(__file__).parent / "data"


def test_tuning_set():
    r = eval_friction.evaluate(DATA / "friction_eval.jsonl")
    assert r["precision"] >= 0.95 and r["recall"] >= 0.9, r


def test_holdout_set():
    r = eval_friction.evaluate(DATA / "friction_holdout.jsonl")
    assert r["f1"] >= 0.85, r
