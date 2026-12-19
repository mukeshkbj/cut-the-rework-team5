# Team 5 · Stream 2, Scaffold it

Model: Qwen2.5-7B-Instruct (Apache 2.0, 7.6B parameters), no training. Drafter: `entry.drafter:draft`, Maya arm full.

## What we built

Maya builds the shortlist and routes the approver. Our addition is a habit-evidence tool that the model calls itself.

We looked at the train data first. Every train desk (36 of 36) picks between eligible people by one ordering over one column, with task fit as the tiebreak. The tool does not know which orderings occur. It tests 16 orderings: 8 columns, each in 2 directions. For each ordering, it counts how many of the desk's past approved plans the ordering reproduces, and it lists the team the ordering would pick for the new request.

The model works in two turns:

1. The model sees the request and the number of past plans available. It calls the tool with a JSON reply, `{"tool": "habit_evidence", "past_plans": N}`, and it chooses N. In practice it asks for 10.
2. The tool returns the 2 best-fitting distinct teams. The model returns `{"assigned": [...]}`. If the answer is unusable, Maya's pick goes in.

The tool call is plain JSON text, so it works on any OpenAI-compatible server without a tool-call parser.

## Tools the model calls

1. Maya gates and shortlist (`baselines/maya_llm.shortlist`, kit tool): the written rules plus the human context.
2. Escalation check (inside `shortlist`, kit tool): a waiver request or too few eligible people goes to the escalation owner.
3. Note check (`entry.drafter.note_asks_waiver`, ours): when a request has a note but no waiver flag, the model reads the note. If the note asks to bend a rule, the plan goes to the escalation owner. In train and dev, every note comes with the waiver flag, so this check is for unseen inputs.
4. Approver routing (`ctr.score.required_approver`, kit tool).
5. Habit evidence (`entry.drafter.habit_evidence`, ours): retrieval over the desk's past plans. It contains no rule or preference for any one desk. Columns: task fit, confirmed hours, HR hours, hourly rate, rest hours, grade, clearance, days until the earliest certificate expires. When no ordering fits two thirds of the past plans, the tool also shows Maya's pick.

## Results on dev (240 tasks, 8 desks)

Final drafter, Ollama (4-bit) on an Apple M4 Pro:

| Run | Maya arm | Right first time | Mean rounds | Escalation first time |
|---|---|---|---|---|
| Maya start (kit) | full | 46.3% | 3.23 | 100% |
| **Ours** | **full** | **99.2%** | **0.008** | **100%** |
| Ours | on | 88.3% | 0.66 | 100% |
| Ours | off | 57.5% | 2.32 | 80.4% |

The gain over the Maya start is 52.9 points. The final drafter uses about 461 tokens per plan.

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

**What did not work.** Without the totals (`draft_raw`), the 7B model scores 50.0%, near the Maya start. Models of 1.5B and 0.5B could not use the evidence reliably. Most of the gain comes from the evidence tool, and the model must still read it correctly.

## Confirmation on an L4 with vLLM

We ran an earlier version (evidence in the prompt, 6 columns, 4 rows) with vLLM 0.11.0 (`--dtype half`) on one NVIDIA L4 through Hugging Face Jobs:

| Maya arm | Right first time | Mean rounds | Seconds per task | Tokens (prompt + output) |
|---|---|---|---|---|
| full | 99.6% | 0.004 | 0.95 | 50,824 + 3,885 |
| on | 88.8% | 0.65 | 1.57 | 89,731 + 6,475 |
| off | 60.4% | 2.27 | 3.26 | 192,684 + 13,369 |

The L4 scores match the Ollama scores for that version. Compute for that L4 job: 0.45 GPU hours, including model load.

## Honest limits

- The tool assumes that a desk's habit is one ordering over one column. That is true for all 44 train and dev desks. A hidden desk with a different kind of habit gets weak evidence, and the tool then shows Maya's pick.
- We chose the 8 columns after we read the data. The orderings are generic, but the column list is ours.
- The final tool-calling drafter has not yet been run on the L4.
