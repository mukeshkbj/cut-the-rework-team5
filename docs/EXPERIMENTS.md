# Experiments behind the entry

All on dev unless stated. Short summary in [WRITEUP.md](../WRITEUP.md).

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

**Fewest past plans** (evidence in the prompt, 6 columns): 1 plan 70.8%, 2 plans 89.2%, 3 plans 92.9%, 6 plans 99.6%, 12 plans 97.9%. With fewer plans, two orderings often explain the history equally well. At 12 plans the evidence alone picks the right team for every dev task, so the extra errors come from the model. Sunday retest with the current single-call format (8 columns, each team once): 6 and 12 plans both 99.6%. Every miss in the four runs (5 at 12 plans and 1 at 6 in the early version; 1 each in the retest) had the right team in the top row with a perfect fit; the model took the second row. Three of the five early misses are on D038.

**Where the human context belongs.** We use it before the model writes: the shortlist is already filtered. The people context is worth about 31 points (57.5% to 88.3%), and the approver context adds about 11 more.

**Habits that one column cannot explain.** The kickoff said the hidden desks are more defence-focused, with staffing requirements that "can be quite interesting". We relabelled the 8 dev desks with random two-column habits and ran the final drafter on 65 of their tasks. The tool's top team was right for all 65, and the model was right first time on 98.5%. With single columns only, the tool's top team was right for about 66% of such tasks (train, offline). On the real desks the two-column rows never appear, so real dev scores do not change.

**Desks with few usable past plans.** Defence-style desk D032 (train) escalates often, so only 3 of its past plans show a choice. Several orderings then fit all 3, and the right team was sometimes not shown. Breaking ties by how common each habit is across the train desks lifted D032 from 75.0% to 97.5% right first time (40 tasks, with the model). The tool's top team on the 6 defence-style train desks rose from 94.0% to 100.0%. These train numbers are in-sample for the habit counts; without D032, fewest hours still leads with 11 desks. Dev is unchanged, because no dev desk has such ties.

**What did not work.** Without the totals (`draft_raw`), the 7B model scores 50.0%, near the Maya start. Models of 1.5B and 0.5B could not use the evidence reliably. A shorter system message cut tokens by 13%, but on a 25-task sample the model then skipped the tool or misread it (20 of 25 right, against 25 of 25), so we kept the longer message. Most of the gain comes from the evidence tool, and the model must still read it correctly.
