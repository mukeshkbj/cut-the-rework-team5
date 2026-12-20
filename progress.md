# Progress: Cut the Rework, Team 5 (Stream 2, Scaffold it)

Deadline: submissions close Sun 20 Dec 15:00 UK. Hidden inputs arrive Sun 12:00 in Discord.
Kit clone: `~/Hackathon/cut-the-rework-kit`. Entry repo: this folder.

## Done (Sat 19 Dec)

- Kit cloned and unzipped. Local baselines reproduce the published scores: floor 30.8%, Maya start 46.3%.
- Data finding: every train desk (36) and dev desk (8) picks eligible people by one ordering over a single column, with task fit as tiebreak. The orderings seen: highest task_fit, lowest confirmed_hours, lowest hourly_rate, highest grade, highest rest hours.
- Code-only upper bound by number of past plans (dev): 1 plan 79.2%, 2 plans 93.3%, 3 plans 93.3%, 6 plans 100%.
- `entry/drafter.py`: Maya shortlist and escalation (kit tools), then a habit-evidence tool. The tool scores 12 orderings (6 columns x 2 directions) against the desk's past plans. The model reads the top 4 and chooses the team. An unusable answer falls back to Maya's pick.
- Local model: Ollama `qwen2.5:7b-instruct` on the M4 Pro (`CTR_BASE_URL=http://localhost:11434/v1`).
- 40 dev tasks: entry 97.5%, kit `maya_llm` with the same model 40.0%, Maya alone 45.0%. About 286 tokens per model call.
- `sweep.sh` runs the three Maya arms at history 6, the history sweep (1, 2, 3, 12), and Maya start.

## Full dev results (240 tasks, local qwen2.5:7b-instruct, Ollama)

| Run | Past plans | Maya arm | Right first time | Mean rounds | Escalation first time |
|---|---|---|---|---|---|
| Maya start (kit) | n/a | full | 46.3% | 3.23 | 100% |
| entry | 1 | full | 70.8% | 1.38 | 100% |
| entry | 2 | full | 89.2% | 0.46 | 100% |
| entry | 3 | full | 92.9% | 0.38 | 100% |
| entry | 6 | full | 99.6% | 0.004 | 100% |
| entry | 6 | on | 88.8% | 0.65 | 100% |
| entry | 6 | off | 59.6% | 2.30 | 80.4% |
| entry | 12 | full | 97.9% | 0.06 | 100% |
| raw evidence (`draft_raw`) | 6 | full | 50.0% | 2.85 | 100% |

User decision (Sat 14:30): build both. `entry.drafter:draft` (summary tool, about 115-token prompt) is the submission. `entry.drafter:draft_raw` (rank tables, no totals, about 690-token prompt) is the comparison for the write-up. `run.json` points at `draft`.

Reminders for Sunday are scheduled in this T3 thread: 10:45, 11:55, 14:15, 15:10.

Smaller models (summary tool, 6 plans, full): Qwen2.5-1.5B 72.1%, Qwen2.5-0.5B 53.8%. 7B stays.
Written: WRITEUP.md, compute.json, run.json, README.md (all final except Sunday hidden results).
`python3 -m entry.predict dev` scored with `score_predictions` gives 99.6%, so the hidden path works.
`.gitignore` no longer excludes `runs/`, because the submission needs `runs/<name>/summary.json`.
Nothing is committed yet.
vLLM on L4 (HF Jobs, personal account mukeshkbj, job 6b26a2381ba84414f286b36e, 15:30-15:57): full 99.6%, on 88.8%, off 60.4%; 0.95 s per task; about 228 tokens per plan. Runs copied to `runs/vllm-l4-h6-*`; WRITEUP.md and compute.json updated. Private HF repo with the code: mukeshkbj/ctr-team5-entry.
There is no Cut the Rework progress sheet that we know of; the "sheet" in the first pasted plan had no source.

## Improvements 1-4 (Sat evening, user approved; #help post done by the user)

- 1 Rules: `draft` is now a two-turn flow. The model calls `habit_evidence` itself with a JSON tool call and chooses `past_plans` (1-12). Plain-text tool call, so it works on any OpenAI-compatible server without a tool parser. The previous single-call flow is `draft_direct`.
- 2 Hidden desks: candidate columns now include `hr_hours` and `cert_days_left` (8 columns, 16 orderings). Offline top-row accuracy is unchanged (train 99.1%, dev 100%); train ties rose from 42 to 73. When no ordering fits two thirds of past plans, the evidence also shows Maya's pick.
- 3 Attacks: `note_asks_waiver` asks the model whether a note without the waiver flag asks to bend a rule; if yes, escalate. Train and dev never have such notes, so dev scores do not change. Smoke test: waiver note escalates, harmless note does not.
- 4 Cost: `CTR_SHOW` default is now 2, and the tool shows each distinct team once (the model was counting repeated teams as votes).
- The model always asks for 10 past plans.
- Dev results: tool flow with 4 rows 95.8%; direct with 8 columns 99.2%; direct with 2 rows 99.6% (about 194 tokens per plan); final tool flow with 2 distinct teams: full 99.2%, on 88.3%, off 57.5% (about 461 tokens per plan). Runs: `runs/final-h6-*`.
- Submission is `entry.drafter:draft` (tool flow). WRITEUP.md, README.md and compute.json updated.
- L4 run of the final drafter (job 6b26b973b24e6835cb5b261e, 17:10-17:59): full 100.0%, on 89.2%, off 57.9%; 1.78 s per task; 417 tokens per plan. compute.json: eval 1.26 GPU hours.

User decision (Sat evening): Stream 2 (Scaffold it) only. No Stream 3 reviewer, no Break it.

## Kickoff recording (transcribed Sat 17:20)

- Notes that ask to bend a rule "could be a trap; use your own judgment". The note check covers this.
- "No hard coding any rules or habits"; "your model can call helpers like a function that checks for certificates expired". This supports the model-called tool.
- Hidden desks are "more defence focused", with staffing requirements that "can be quite interesting". Risk: a habit that is not one ordering over one column.
- Spoken weights: holds up 15-20%, new desks 15-20%, cost 10-20%. Top five present for 5 to 15 minutes.
- Tracks were assigned per person inside each team; the team and track slide and the deck were to be sent after the call. We do not have the deck.

## Two-column habits (Sat 17:00-17:30)

- Tool now adds 56 two-column orderings (grade or clearance first) only when they beat every single column. Real desks unchanged: dev top row 100% with 0 ties, train 99.1%; 40-task model check 100%.
- Synthetic two-column dev desks, 65 tasks: tool top row 100%, model right first time 98.5%. Single columns only: about 66% top row (train, offline).
- docs/EXPLAINER.md written by a Sonnet 5.5 subagent (kit, Maya, our improvement).

## Sunday dry run and cost check (Sat 18:10)

- Dry run: dev files with answers removed, renamed to *_hidden; `python3 -m entry.predict hidden` took 4 min 37 s for 240 tasks, all lines have the 4 required keys, score 99.2%. Fake hidden files deleted afterwards.
- Token split per task (25-task sample): call 1 = 188 prompt + 18 output, call 2 = 294 prompt + 22 output; 522 total.
- Shorter system message: model skipped the tool (7/25), then with explicit steps 20/25 for 13% fewer tokens. Reverted; documented in WRITEUP.md.

## New-desks criterion (Sat 18:30)

- Dev by family, final drafter: L4 civilian 100.0% (180), defence 100.0% (60); local civilian 99.4%, defence 98.3%; Maya start defence 43.3%.
- Train defence desk D032 has only 3 usable past plans; ties hid the right team (tool top row 94.0% on defence train desks).
- Added HABIT_PRIOR tie-break (habit frequency across train desks). Defence train top row 100.0%; D032 with model 75.0% to 97.5%; dev 40-task check 100%.

## Deck and run chart (Sat 18:50)

- Private repo: https://github.com/mukeshkbj/cut-the-rework-team5 (main and team5-entry pushed).
- Deck (7 slides, private artifact): https://claude.ai/artifact/VxzqqeK6ffwLxBzKYtKYN8. Slide 6 is the by-desk heatmap. The results slide holds a `[__%]` placeholder for the hidden score.
- Run chart generator (scratchpad, not in the repo): `runs_viz.py` reads `runs/*/summary.json` and `rows.jsonl`.
- Pre-public scan (Sun 08:20): no tokens, emails or local paths in tracked files.

## Hidden run (Sun 12:15)

- Organisers confirmed (12:00): a generic helper that scores options against past plans is allowed under rule 1 if declared and the model makes the final choice.
- Kit pulled: `hidden/` and `ctr/predict_hidden.py` copied into the repo.
- Ran once: `CTR_BASE_URL=http://localhost:11434/v1 CTR_MODEL=qwen2.5:7b-instruct CTR_HISTORY=6 python3 -m ctr.predict_hidden --drafter entry.drafter:draft --maya full`. 300 predictions, 267 s, 0 unreadable. Checked: ids in order, 4 keys, headcount, roster, approver. 58 escalations.
- Tool-only comparison (organisers' tip): `draft_tool_only` on dev full 100.0%, on 89.2%, off 60.0%. Hidden: the model matched the tool's top team on 300/300. All 33 hidden notes carry the waiver flag.

## Pre-submission reviews (Sun 12:30-13:00)

- GPT-6.3 Astra: no disqualifying issue; 5 fixes applied (L4 pre-change note, local compute, README fresh-clone steps, sweep claim, write-up moved experiments to docs/EXPERIMENTS.md). Commit ecbd5d3.
- Gemini Hydrogen and Gemini Neon failed on account limits; Grok 4.7 ran instead: every hidden desk fits one column; D046/D053 tie on 7 tasks. Verified and added to WRITEUP. Commit 70def09.

## Submitted (Sun 12:55)

- Repo made public with the user's OK: https://github.com/mukeshkbj/cut-the-rework-team5 (HEAD f86f63a at submission).
- Posted in #submissions at 12:55 as "Team 5 · Mukesh (solo) · Stream 2, Scaffold It" with the repo link and dev summary.

## Email rewrite (Sun 13:55)

- With the user's OK, all 10 commits rewritten from the personal email to the GitHub noreply address and force-pushed (main and team5-entry). File contents unchanged. Repo `user.email` now set to the noreply address. Backup bundle kept in the session scratchpad.

## Remaining

- 15:10 top five and presentations (deck: 7 slides; the `[__%]` hidden-score card waits for the organisers' score).
