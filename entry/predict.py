"""First-pass predictions for a split: python3 -m entry.predict hidden > predictions_hidden.jsonl"""
import json
import sys
from pathlib import Path

from ctr.score import load_split, view
from entry.drafter import draft

split = sys.argv[1] if len(sys.argv) > 1 else "hidden"
tasks, cards, history = load_split(Path(__file__).resolve().parent.parent / "data", split)
seen = {d: [view(h, keep_answer=True) for h in hs] for d, hs in history.items()}
for task in tasks:
    plan = draft(view(task), cards[task["desk_id"]], seen.get(task["desk_id"], []), [])
    print(json.dumps({"task_id": task["task_id"], **plan}))
