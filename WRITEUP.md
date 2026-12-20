# Team 5 · Stream 2, Scaffold it

Model: Qwen2.5-7B-Instruct (Apache 2.0, 7.6B parameters), no training. Drafter: `entry.drafter:draft`, Maya arm full.

## What we built

Maya builds the shortlist and routes the approver. Our addition is a habit-evidence tool that the model calls itself.

We looked at the train data first. Every train desk (36 of 36) picks between eligible people by one ordering over one column, with task fit as the tiebreak. The tool does not know which orderings occur. It tests 16 orderings: 8 columns, each in 2 directions. For each ordering, it counts how many of the desk's past approved plans the ordering reproduces, and it lists the team the ordering would pick for the new request. If no single column explains every past plan, the tool also tests 56 two-column orderings (grade or clearance first, then another column). It shows a two-column ordering only when it explains more past plans than every single column.

The model works in two turns:

1. The model sees the request and the number of past plans available. It calls the tool with a JSON reply, `{"tool": "habit_evidence", "past_plans": N}`, and it chooses N. In practice it asks for 10.
2. The tool returns the 2 best-fitting distinct teams. The model returns `{"assigned": [...]}`. If the answer is unusable, Maya's pick goes in.

The tool call is plain JSON text, so it works on any OpenAI-compatible server without a tool-call parser.

## Tools the model calls

1. Maya gates and shortlist (`baselines/maya_llm.shortlist`, kit tool): the written rules plus the human context.
2. Escalation check (inside `shortlist`, kit tool): a waiver request or too few eligible people goes to the escalation owner.
3. Note check (`entry.drafter.note_asks_waiver`, ours): when a request has a note but no waiver flag, the model reads the note. If the note asks to bend a rule, the plan goes to the escalation owner. In train and dev, every note comes with the waiver flag, so this check is for unseen inputs.
4. Approver routing (`ctr.score.required_approver`, kit tool).
5. Habit evidence (`entry.drafter.habit_evidence`, ours): retrieval over the desk's past plans. It contains no rule or preference for any one desk. Columns: task fit, confirmed hours, HR hours, hourly rate, rest hours, grade, clearance, days until the earliest certificate expires. Two-column orderings appear only when they beat every single column. When orderings tie, the tool lists first the habit that is most common across the 36 train desks (fewest confirmed hours on 12 desks, lowest rate on 7, highest grade on 7, highest task fit on 5, most rest on 5). When no ordering fits two thirds of the past plans, the tool also shows Maya's pick.

## Results on dev (240 tasks, 8 desks)

Final drafter, Ollama (4-bit) on an Apple M4 Pro:

| Run | Maya arm | Right first time | Mean rounds | Escalation first time |
|---|---|---|---|---|
| Maya start (kit) | full | 46.3% | 3.23 | 100% |
| **Ours** | **full** | **99.2%** | **0.008** | **100%** |
| Ours | on | 88.3% | 0.66 | 100% |
| Ours | off | 57.5% | 2.32 | 80.4% |

The gain over the Maya start is 52.9 points locally and 53.7 points on the L4 (100.0%). The final drafter uses about 417 tokens per plan on the L4.

## How we got here

| Version | Right first time | Tokens per plan |
|---|---|---|
| Kit `maya_llm`, same model (first 40 tasks) | 40.0% | about 1,600 per call |
| Evidence in the prompt, 6 columns, 4 rows | 99.6% | about 228 |
| Evidence in the prompt, 8 columns, 2 rows | 99.6% | about 194 |
| Model calls the tool, 4 rows | 95.8% | |
| **Model calls the tool, 2 distinct teams (final)** | **99.2%** | **about 461** |
| Raw rank tables, no totals (`draft_raw`) | 50.0% | about 690 |
| Evidence in the prompt, Qwen2.5-1.5B | 72.1% | |
| Evidence in the prompt, Qwen2.5-0.5B | 53.8% | |

The single-call version (`entry.drafter:draft_direct`) scores 0.4 points more on dev and uses less than half the tokens. We submit the tool-calling version, because rule 1 asks the model to call its tools and make the choice. At 4 rows, the model counted repeated teams as votes: three weak orderings that picked the same team outvoted one ordering that fit 10 of 10 past plans. Showing each distinct team once fixed this.

## What the runs show

**Fewest past plans** (evidence in the prompt, 6 columns): 1 plan 70.8%, 2 plans 89.2%, 3 plans 92.9%, 6 plans 99.6%, 12 plans 97.9%. With fewer plans, two orderings often explain the history equally well. At 12 plans the evidence alone picks the right team for every dev task, so the extra errors come from the model.

**Where the human context belongs.** We use it before the model writes: the shortlist is already filtered. The people context is worth about 31 points (57.5% to 88.3%), and the approver context adds about 11 more.

**Habits that one column cannot explain.** The kickoff said the hidden desks are more defence-focused, with staffing requirements that "can be quite interesting". We relabelled the 8 dev desks with random two-column habits and ran the final drafter on 65 of their tasks. The tool's top team was right for all 65, and the model was right first time on 98.5%. With single columns only, the tool's top team was right for about 66% of such tasks (train, offline). On the real desks the two-column rows never appear, so real dev scores do not change.

**Desks with few usable past plans.** Defence-style desk D032 (train) escalates often, so only 3 of its past plans show a choice. Several orderings then fit all 3, and the right team was sometimes not shown. Breaking ties by how common each habit is across the train desks lifted D032 from 75.0% to 97.5% right first time (40 tasks, with the model). The tool's top team on the 6 defence-style train desks rose from 94.0% to 100.0%. These train numbers are in-sample for the habit counts; without D032, fewest hours still leads with 11 desks. Dev is unchanged, because no dev desk has such ties.

**What did not work.** Without the totals (`draft_raw`), the 7B model scores 50.0%, near the Maya start. Models of 1.5B and 0.5B could not use the evidence reliably. A shorter system message cut tokens by 13%, but on a 25-task sample the model then skipped the tool or misread it (20 of 25 right, against 25 of 25), so we kept the longer message. Most of the gain comes from the evidence tool, and the model must still read it correctly.

**What the model adds.** The organisers asked teams to report the tool's top pick on its own beside the full entry. `entry.drafter:draft_tool_only` uses Maya's shortlist and the tool's top row, with no model call. On dev it scores 100.0% right first time with full context, 89.2% with people context and 60.0% with none (`runs/tool-only-h6-*`). The full entry scores 100.0%, 89.2% and 57.9% on the L4. On the hidden desks the model chose the tool's top team on all 300 tasks. So on this data the model adds no measurable accuracy over the top pick. It makes the final choice, as rule 1 requires. It also reads notes that ask to bend a rule without the waiver flag. On the hidden desks all 33 notes carry the flag, so Maya escalates them first.

## Hidden run

One run on Sunday after the 12:00 release, with `python -m ctr.predict_hidden --drafter entry.drafter:draft --maya full`, local Ollama `qwen2.5:7b-instruct`, `CTR_HISTORY=6`. 300 tasks on 10 desks in 267 seconds. Every line has the four keys, and every plan that is not an escalation has the right headcount from the roster and an approver. 58 tasks escalate.

## Confirmation on an L4 with vLLM

We reran the final drafter with vLLM 0.11.0 (`--dtype half`) on one NVIDIA L4 through Hugging Face Jobs. That is the organisers' rerun GPU.

| Maya arm | Right first time | Mean rounds | Escalation first time | Seconds per task | Tokens (prompt + output) | Tokens per plan |
|---|---|---|---|---|---|---|
| **full** | **100.0%** | **0** | **100%** | **1.78** | 92,724 + 7,283 | 417 |
| on | 89.2% | 0.65 | 100% | 2.95 | 159,764 + 12,158 | 716 |
| off | 57.9% | 2.38 | 80.4% | 6.27 | 347,550 + 25,810 | 1,556 |

The L4 score is 0.8 points above the local Ollama score (99.2%), inside the two-point rerun rule. An earlier version (evidence in the prompt, single call) scored 99.6% on the same L4 at 0.95 seconds per task. We added the two-column orderings and the tie-break after this run. Neither changes the evidence on the real dev desks, and a local 40-task check after each change scored 100%. Escalation tasks use no tokens. Evaluation compute across both L4 jobs: 1.26 GPU hours, including model loads. No training.

## Honest limits

- The tool covers habits that are one ordering over one column, or over two columns with grade or clearance first. All 44 train and dev desks use one column. A hidden desk with another kind of habit gets weak evidence, and the tool then shows Maya's pick.
- We chose the 8 columns after we read the data. The orderings are generic, but the column list is ours.
