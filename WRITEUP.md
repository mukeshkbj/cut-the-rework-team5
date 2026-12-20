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

## Confirmation on an L4 with vLLM

We reran the final drafter with vLLM 0.11.0 (`--dtype half`) on one NVIDIA L4 through Hugging Face Jobs. That is the organisers' rerun GPU.

| Maya arm | Right first time | Mean rounds | Escalation first time | Seconds per task | Tokens (prompt + output) | Tokens per plan |
|---|---|---|---|---|---|---|
| **full** | **100.0%** | **0** | **100%** | **1.78** | 92,724 + 7,283 | 417 |
| on | 89.2% | 0.65 | 100% | 2.95 | 159,764 + 12,158 | 716 |
| off | 57.9% | 2.38 | 80.4% | 6.27 | 347,550 + 25,810 | 1,556 |

The L4 score is 0.8 points above the local Ollama score (99.2%), inside the two-point rerun rule. An earlier version (evidence in the prompt, single call) scored 99.6% on the same L4 at 0.95 seconds per task. We added the two-column orderings and the tie-break after this run, so these are pre-change measurements. On dev, the tool's top team is unchanged on all 194 tasks that reach the model; a lower row changes on 4 of them. A local 40-task check after each change scored 100%. Escalation tasks use no tokens. Evaluation compute: 1.26 L4 GPU hours across both jobs, including model loads; about 1.46 hours of logged local runs on the M4 Pro (integrated GPU, Ollama 4-bit), plus 267 seconds for the hidden run. No training.

## What the model adds

The organisers asked teams to report the tool's top pick on its own beside the full entry. `entry.drafter:draft_tool_only` uses Maya's shortlist and the tool's top row, with no model call. On dev it scores 100.0% right first time with full context, 89.2% with people context and 60.0% with none (`runs/tool-only-h6-*`). The full entry scores 100.0%, 89.2% and 57.9% on the L4. On the hidden desks the model chose the tool's top team on all 300 tasks. So on this data the model adds no measurable accuracy over the top pick. It makes the final choice, as rule 1 requires. It also reads notes that ask to bend a rule without the waiver flag. On the hidden desks all 33 notes carry the flag, so Maya escalates them first.

## Hidden run

One run on Sunday after the 12:00 release, with `python -m ctr.predict_hidden --drafter entry.drafter:draft --maya full`, local Ollama `qwen2.5:7b-instruct` at temperature 0. The model chooses how many past plans to read (on dev it always asked for 10); `CTR_HISTORY=6` is only the fallback when it gives no number. 300 tasks on 10 desks in 267 seconds. Every line has the four keys, and every plan that is not an escalation has the right headcount from the roster and an approver. 58 tasks escalate.

What the tool saw on the hidden desks (no answers, so not a score): on every one of the 10 desks, a single-column ordering reproduces all of the desk's past plans the tool checked (7 to 10 per desk, including the 4 defence-style desks). No two-column ordering was needed. On D046 and D053, "fewest confirmed hours" and "fewest HR hours" tie. The tie-break put confirmed hours first. The two orderings pick different teams on 7 tasks (D046-T019, T030, T041; D053-T016, T022, T025, T039).

## Honest limits

- The tool covers habits that are one ordering over one column, or over two columns with grade or clearance first. All 44 train and dev desks and all 10 hidden desks fit a single column. A desk with another kind of habit would get weak evidence, and the tool would then show Maya's pick.
- When two habits fit every past plan, the tie-break uses how common each habit is on the train desks. If a hidden desk follows the less common one, its 3 or 4 tied tasks miss.
- We chose the 8 columns after we read the data. The orderings are generic, but the column list is ours.
- The hidden run used 4-bit Ollama; the organisers rerun FP16 vLLM. On dev the two differ by 0.8 points.

How we got here, the past-plans sweep and the other experiments: [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).
