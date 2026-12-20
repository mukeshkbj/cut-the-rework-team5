# Cut the Rework · Team 5 · Stream 2 (Scaffold it)

Qwen2.5-7B-Instruct with no training. Maya builds the shortlist. The model calls a habit-evidence tool, which tests orderings against the desk's past plans, and then chooses the team. See [WRITEUP.md](WRITEUP.md).

Dev: 100.0% right first time on an L4 with vLLM, 99.2% locally (Maya start: 46.3%). Hidden predictions: [predictions_hidden.jsonl](predictions_hidden.jsonl).

## Rerun

Python 3.10+ and the standard library only.

```bash
tar -xzf data.tgz                     # dev and train data into data/
vllm serve Qwen/Qwen2.5-7B-Instruct --max-model-len 4096 --dtype half   # in its own terminal
```

Then, in a second terminal:

```bash
export CTR_BASE_URL=http://localhost:8000/v1 CTR_MODEL=Qwen/Qwen2.5-7B-Instruct CTR_HISTORY=6
python3 -m ctr.run --split dev --drafter entry.drafter:draft --name entry
python3 -m ctr.predict_hidden --drafter entry.drafter:draft --maya full --out rerun_hidden.jsonl
```

`--out` keeps the submitted `predictions_hidden.jsonl` intact. The model chooses how many past plans to read (on dev it always asked for 10); `CTR_HISTORY` is only the fallback when it gives no number.

`ctr/`, `baselines/`, `data.tgz` and `hidden/` come from the organisers' kit (Apache 2.0, WORK-SELF Ltd). `sweep.sh` reruns the main ablations with the current drafter; the numbers in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md) come from the versions named there, and their logs are in `runs/`.
