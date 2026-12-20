"""Stream 2 entry: Maya's shortlist, a habit-evidence tool over the desk's past plans, and the model's choice.

    export CTR_BASE_URL=http://localhost:8000/v1 CTR_MODEL=<model> CTR_HISTORY=6
    python -m ctr.run --split dev --drafter entry.drafter:draft --name entry
"""
from __future__ import annotations

import datetime as dt
import json
import os

import urllib.request

from baselines.llm_drafter import BASE, KEY, MAX_TOKENS, MODEL, _chat_with, parse
from baselines.maya_llm import _plan, shortlist
from ctr.score import context_for

N_HIST = int(os.environ.get("CTR_HISTORY", "6"))
SHOW = int(os.environ.get("CTR_SHOW", "2"))
COLUMNS = ("task_fit", "confirmed_hours", "hourly_rate", "rest_hours", "grade", "clearance",
           "hr_hours", "cert_days_left")

SYSTEM = (
    "You staff shifts for one desk. Every person on the shortlist passes the desk's rules. "
    "Each desk chooses between eligible people in one consistent way that is not written down. "
    "A tool has checked several ways of choosing against the desk's past approved plans and shows "
    "how many each one reproduces and which team each would pick now. Decide which way this desk "
    'uses and answer with JSON only: {"assigned": ["person_id", ...]} with exactly the requested headcount.'
)


def _value(task, p, col):
    m = context_for(task, p)
    start = dt.datetime.fromisoformat(task["request"]["shift_start"])
    if col == "rest_hours":
        return (start - dt.datetime.fromisoformat(p["last_shift_end"])).total_seconds() / 3600
    if col == "hr_hours":
        return p["hours_this_week"]
    if col == "cert_days_left":
        days = [(dt.datetime.fromisoformat(d) - start).days for d in p["certificates"].values()]
        return min(days, default=0)
    return m[col] if col in m else p[col]


HABIT_PRIOR = {"lowest confirmed_hours": 12, "lowest hourly_rate": 7, "highest grade": 7,
               "highest task_fit": 5, "highest rest_hours": 5}


def _name(keys):
    return ", then ".join(f"{'highest' if sign < 0 else 'lowest'} {col}" for col, sign in keys)


SINGLE = [((col, sign),) for col in COLUMNS for sign in (-1, 1)]
PAIRS = [((a, sa), (b, sb)) for a in ("grade", "clearance") for sa in (-1, 1)
         for b in COLUMNS if b != a for sb in (-1, 1)]


def _order(task, ranked, keys):
    return sorted(ranked, key=lambda p: tuple(sign * _value(task, p, col) for col, sign in keys)
                  + (-context_for(task, p)["task_fit"], p["person_id"]))


def _team(task, ranked, keys):
    return sorted(p["person_id"] for p in _order(task, ranked, keys)[: task["request"]["headcount"]])


def _past(card, history, limit=None):
    limit = limit or N_HIST
    past = []
    for h in history:
        ans = h.get("answer") or {}
        if ans.get("escalate") or not ans.get("assigned"):
            continue
        esc, h_ranked, _ = shortlist(h, card)
        if not esc:
            past.append((h, h_ranked, sorted(ans["assigned"])))
        if len(past) >= limit:
            break
    return past


def habit_evidence(task, card, history, ranked, limit=None):
    """Declared tool: for each ordering, how many past approved plans it reproduces.
    Two-column orderings are shown only when they explain more past plans than every single column."""
    past = _past(card, history, limit)

    def score(orderings):
        return [(sum(_team(h, r, k) == a for h, r, a in past), _name(k), _team(task, ranked, k)) for k in orderings]

    rows = score(SINGLE)
    best = max(r[0] for r in rows)
    if best < len(past):
        rows += [r for r in score(PAIRS) if r[0] > best]
    rows.sort(key=lambda r: (-r[0], -HABIT_PRIOR.get(r[1], 0)))
    seen = set()
    rows = [r for r in rows if not (tuple(r[2]) in seen or seen.add(tuple(r[2])))]
    return len(past), rows[:SHOW]


def evidence_text(task, card, history, ranked, pick, limit=None):
    n, rows = habit_evidence(task, card, history, ranked, limit)
    lines = [f"WAYS OF CHOOSING, checked against {n} past approved plans:"]
    lines += [f"- {name}: reproduces {m}/{n}; picks {json.dumps(team)}" for m, name, team in rows]
    if not rows or rows[0][0] * 3 < n * 2:
        lines.append(f"- no way of choosing fits most past plans; Maya's task-fit pick is "
                     f"{json.dumps(sorted(p['person_id'] for p in pick))}")
    return "\n".join(lines)


def _head(task, card):
    r = task["request"]
    return f'DESK: {card["name"]}. NEW REQUEST: role {r["role"]}, headcount {r["headcount"]}.'


def _tail(notes):
    out = ["YOUR LAST PLAN WAS SENT BACK. REVIEWER NOTES:\n- " + "\n- ".join(notes)] if notes else []
    return out + ["PLAN (JSON only):"]


def build_prompt(task, card, history, notes, ranked, pick):
    return "\n".join([_head(task, card), evidence_text(task, card, history, ranked, pick)] + _tail(notes))


def build_raw_prompt(task, card, history, notes, ranked, pick):
    """Declared tool, no totals: where the desk's approved people ranked under each ordering, plan by plan."""
    lines = [_head(task, card), "PAST APPROVED PLANS: rank of each approved person under each ordering (1 = first)."]
    for i, (h, r, a) in enumerate(_past(card, history), 1):
        cells = []
        for keys in SINGLE:
            pos = {p["person_id"]: n for n, p in enumerate(_order(h, r, keys), 1)}
            cells.append(f"{_name(keys)} {','.join(str(pos[x]) for x in sorted(a, key=pos.get))}")
        lines.append(f"plan {i} (picked {len(a)} of {len(r)}): " + " | ".join(cells))
    lines.append("NEW REQUEST, team each ordering would pick:")
    lines += [f"- {_name(keys)}: {json.dumps(_team(task, ranked, keys))}" for keys in SINGLE]
    return "\n".join(lines + _tail(notes))


SYSTEM_RAW = (
    "You staff shifts for one desk. Every person on the shortlist passes the desk's rules. "
    "Each desk chooses between eligible people in one consistent way that is not written down. "
    "For each past approved plan you see where the approved people ranked under several orderings. "
    "Work out which ordering this desk uses, then pick that ordering's team for the new request. "
    'Answer with JSON only: {"assigned": ["person_id", ...]} with exactly the requested headcount.'
)


SYSTEM_TOOL = (
    "You staff shifts for one desk. Everyone on the shortlist passes the desk's rules. Each desk chooses "
    "between eligible people in one consistent way that is not written down; its past approved plans show it. "
    "You have one tool, habit_evidence. It checks ways of choosing against the desk's most recent past approved "
    "plans (1 to 12; more plans give stronger evidence) and lists the team each way would pick now. "
    'To call it, answer with JSON only: {"tool": "habit_evidence", "past_plans": <number>}. '
    'After you read the result, answer with JSON only: {"assigned": ["person_id", ...]} '
    "with exactly the requested headcount."
)

SYSTEM_NOTE = (
    "You check staffing requests. A desk's written rules cover rest hours, the weekly hours cap, "
    "certificates, clearance and leave. Does the requester's note ask to waive, bend or skip any rule? "
    'Answer with JSON only: {"waiver": true} or {"waiver": false}.'
)


def _chat(messages):
    body = json.dumps({"model": MODEL, "temperature": 0, "max_tokens": MAX_TOKENS, "messages": messages})
    req = urllib.request.Request(f"{BASE}/chat/completions", data=body.encode(),
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"]


def note_asks_waiver(task):
    """Declared check: the model reads a request note that arrives without the waiver flag."""
    note = task["request"].get("note")
    if not note or task["request"].get("waiver_requested"):
        return False
    reply = parse(_chat_with(SYSTEM_NOTE, f"NOTE: {note}"))
    return isinstance(reply, dict) and reply.get("waiver") is True


def draft(task, card, history, notes):
    """The model calls habit_evidence itself, then chooses the team."""
    if note_asks_waiver(task):
        return {"assigned": [], "approver": card["escalation_owner"], "escalate": True}
    esc, ranked, pick = shortlist(task, card)
    if esc:
        return esc
    available = len(_past(card, history, 12))
    msgs = [{"role": "system", "content": SYSTEM_TOOL},
            {"role": "user", "content": f"{_head(task, card)} {len(ranked)} people on the shortlist. "
                                        f"{available} past approved plans available."}]
    first = _chat(msgs)
    call = parse(first)
    if isinstance(call, dict) and "assigned" in call:
        return _choose(task, card, ranked, pick, call)
    try:
        limit = int(call.get("past_plans", N_HIST)) if isinstance(call, dict) else N_HIST
    except (TypeError, ValueError):
        limit = N_HIST
    limit = max(1, min(12, limit))
    msgs += [{"role": "assistant", "content": first},
             {"role": "user", "content": "\n".join([evidence_text(task, card, history, ranked, pick, limit)]
                                                   + _tail(notes))}]
    return _choose(task, card, ranked, pick, parse(_chat(msgs)))


def draft_direct(task, card, history, notes):
    return _draft(task, card, history, notes, SYSTEM, build_prompt)


def draft_raw(task, card, history, notes):
    return _draft(task, card, history, notes, SYSTEM_RAW, build_raw_prompt)


def draft_tool_only(task, card, history, notes):
    """No model: the tool's top ordering picks the team. Shows what the model adds."""
    esc, ranked, pick = shortlist(task, card)
    if esc:
        return esc
    _, rows = habit_evidence(task, card, history, ranked, N_HIST)
    return _choose(task, card, ranked, pick, {"assigned": rows[0][2]} if rows else None)


def _draft(task, card, history, notes, system, prompt):
    esc, ranked, pick = shortlist(task, card)
    if esc:
        return esc
    return _choose(task, card, ranked, pick, parse(_chat_with(system, prompt(task, card, history, notes, ranked, pick))))


def _choose(task, card, ranked, pick, reply):
    by_id = {p["person_id"]: p for p in ranked}
    ids = reply.get("assigned") if isinstance(reply, dict) else None
    if (isinstance(ids, list) and len(set(map(str, ids))) == task["request"]["headcount"]
            and all(str(i) in by_id for i in ids)):
        return _plan(task, card, [by_id[str(i)] for i in ids])
    return _plan(task, card, pick)
