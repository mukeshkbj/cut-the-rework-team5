# Cut the Rework: explainer for Team 5, Stream 2 (Scaffold it)

The hackathon runs Fri 18 to Sun 20 Dec 2026, hosted by WORK-SELF. You work solo in Stream 2: an agent around a fixed open model, with no training. The agent staffs shifts, and a reviewer must approve its first plan.

## A. What the starter kit provides

Each task gives a request (role, shift start, shift length, headcount, sometimes a note), the roster, the desk card with the written rules, 12 past approved plans, and the `maya` block. You return a plan: assigned people, an approver, and an escalate flag.

**Folders**
- `data/`: desk cards, history, tasks and Stream 3 reviewer items, as `.jsonl`. `baselines/`: four starting drafters.
- `ctr/`: `score.py` (reviewer and loop), `run.py` (runs a drafter, writes `summary.json`), `score_reviewer.py` (Stream 3).
- `streams/`: one guide per stream. `runs/`: the reference runs `floor` and `maya-start`.
- Top level: README, SUBMISSION, JUDGING, LICENSE and the archives.

**Data format.** Each line of `tasks_dev.jsonl` holds `task_id`, `desk_id`, `request`, `roster`, `maya` and `answer`. A history line has the same shape. A desk card holds `rules`, `roles`, `sign_off` and `escalation_owner`.

**The harness.** `review()` plays the reviewer. It approves a plan only if the plan equals the desk's approved plan. Otherwise it sends back notes. `run()` drafts, reviews and revises, up to 5 revisions. Right first time means approved on the first draft. Mean correction rounds scores 0 for first-time approval and 6 for never approved.

**Splits.** Train has 36 desks (6 defence-style) and 1,440 tasks. Dev has 8 desks (2 defence-style) and 240 tasks. The hidden test has 10 desks (4 defence-style). The organisers release its inputs on Sunday at 12:00 UK and score it once.

**Maya arms.** `off` shows the HR record only. `on` adds people context. `full` adds approver context and is the default.

**Baselines on dev**

| Baseline | Maya arm | Right first time | Mean rounds |
|---|---|---|---|
| `policy_only` (floor) | off | 30.8% | 4.15 |
| `maya_staffing` | on | 42.5% | 3.45 |
| `maya_staffing` | full | 46.3% | 3.23 |
| Best possible, every habit learned | off / on / full | 60.8% / 89.2% / 100% | 2.35 / 0.65 / 0 |

`maya_llm` adds a model with Maya's pick as fallback, so it starts at 46.3%. `llm_drafter` has no Maya tools and starts near 0%.

## B. What Maya is

Maya is WORK-SELF's human-context layer. It holds what a staffing system of record does not. For each person, the `maya` block gives confirmed hours (the HR record can be out of date), whether an Andon is open (a blocker they raised that is not resolved), task fit, and whether the person must be consulted first. For the desk, it gives what the team lead may sign.

`baselines/maya_staffing.py` works in this order:
1. It escalates a waiver request to the escalation owner.
2. It gates people: leave, not deployable, open Andon, certificates, clearance, rest hours, and the weekly cap on confirmed hours.
3. It escalates if too few people pass.
4. It ranks the rest by task fit. The cost ladder sets the approver. The approver context moves a team-lead plan to the desk manager for an out-of-hours shift, a large team, or a person who must be consulted.

`baselines/maya_llm.py` reuses these steps and adds a ranked shortlist. The model picks from the shortlist using past plans.

Maya alone gets 46.3% because it ranks by task fit only. Each desk has one unwritten habit for choosing between eligible people. The habit appears only in past approved plans, and Maya cannot see it.

## C. What we improve and how

The gap to close runs from 46.3% to near 100%. In the train data, all 36 desks pick between eligible people by one ordering over one column, with task fit as the tiebreak.

**Our changes** (`entry/drafter.py`, Qwen2.5-7B-Instruct, no training):
- **Habit-evidence tool.** It tests 16 orderings: 8 columns, each in 2 directions. It counts how many past plans each ordering reproduces and lists the team each would pick now.
- **The model calls the tool.** The model sends `{"tool": "habit_evidence", "past_plans": N}` and chooses N. In practice it asks for 10. The tool returns the 2 best distinct teams, and the model returns the team. An unusable answer falls back to Maya's pick.
- **Note check.** If a request has a note but no waiver flag, the model reads the note. If the note asks to bend a rule, the plan goes to the escalation owner. Train and dev never need it.

**Results on dev (240 tasks)**

| Run | Maya arm | Right first time | Mean rounds | Escalation first time |
|---|---|---|---|---|
| Maya start (kit) | full | 46.3% | 3.23 | 100% |
| Ours | full | 99.2% | 0.008 | 100% |
| Ours | on | 88.3% | 0.66 | 100% |
| Ours | off | 57.5% | 2.32 | 80.4% |

The gain over the Maya start is 52.9 points, at about 461 tokens per plan.

## Judging weights (Streams 1 and 2)

- 40%: right first time on the hidden desks.
- 15%: holds up (second scorer and Stream 3 breaks).
- 15%: works on new desks, including the four defence-style desks alone.
- 20%: cost (half tokens per approved plan, a quarter seconds per task on the L4, a quarter training GPU hours).
- 10%: write-up.

Judges score Maya-based entries on their gain over the Maya start, not their raw score.

## Main risks

- **Rule 1.** The model must choose the people. Code that hard-codes a desk's rules or preferences is not eligible. Our tool holds no desk rule.
- **Unseen hidden desks.** The tool covers one-column habits and two-column habits that start with grade or clearance. On synthetic two-column dev desks, the model was right first time on 98.5%. A hidden desk with another kind of habit gets weak evidence, and the tool then shows Maya's pick.
- **Two-point reproducibility rule.** If the organisers cannot get within two points of your submitted score on their L4, the entry drops out of the top five. The tool-calling drafter scored 100.0% on dev on an L4 with vLLM, 0.8 points above the local run.
