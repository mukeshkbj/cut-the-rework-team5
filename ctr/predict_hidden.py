"""Run your drafter on the hidden test inputs ONCE (first pass only) and write predictions_hidden.jsonl.

    python -m ctr.predict_hidden --drafter baselines.maya_llm:draft --maya full
    python -m ctr.predict_hidden --drafter my_module:draft --maya full --out predictions_hidden.jsonl

Reads the four files in hidden/ (tasks, desks, history, reviewer). Your drafter is called exactly as in
ctr.run, draft(task, desk_card, desk_history, notes), with notes=[] because Sunday is first pass only.
No answers are in the hidden files, so this prints no score: the organisers score it after 15:00.
"""
from __future__ import annotations

import argparse
import importlib
import json
import time
from pathlib import Path

from .score import load_split, normalise, view

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--drafter", required=True, help="module:function, the same one you used with ctr.run")
    ap.add_argument("--maya", default="full", choices=["off", "on", "full"])
    ap.add_argument("--hidden", default=str(ROOT / "hidden"), help="folder holding the four hidden files")
    ap.add_argument("--out", default="predictions_hidden.jsonl")
    args = ap.parse_args()

    mod, fn = args.drafter.split(":")
    draft = getattr(importlib.import_module(mod), fn)
    tasks, cards, history = load_split(Path(args.hidden), "hidden")
    seen = {d: [view(h, args.maya, keep_answer=True) for h in hs] for d, hs in history.items()}

    t0, bad = time.time(), 0
    with open(args.out, "w") as f:
        for i, task in enumerate(tasks, 1):
            try:
                plan = normalise(draft(view(task, args.maya), cards[task["desk_id"]], seen.get(task["desk_id"], []), []))
            except Exception as e:  # keep going: one failed task should not lose the whole run
                print(f"{task['task_id']}: drafter error {e!r}")
                plan = None
            if plan is None:
                bad += 1
                plan = {"assigned": [], "approver": "", "escalate": False}
            f.write(json.dumps({"task_id": task["task_id"], **plan}) + "\n")
            if i % 25 == 0:
                print(f"{i}/{len(tasks)} tasks done")
    print(f"Wrote {len(tasks)} predictions to {args.out} in {time.time() - t0:.0f}s"
          + (f" ({bad} unreadable plans written as empty)" if bad else ""))


if __name__ == "__main__":
    main()
