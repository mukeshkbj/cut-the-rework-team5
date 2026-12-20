# Cut the Rework · Team 5 · Stream 2 (Scaffold it)

Qwen2.5-7B-Instruct with no training. Maya builds the shortlist. The model calls a habit-evidence tool, which tests 16 orderings against the desk's past plans, and then chooses the team. See [WRITEUP.md](WRITEUP.md).

Dev: 100.0% right first time on an L4 with vLLM, 99.2% locally (Maya start: 46.3%).

## Rerun

Python 3.10+ and the standard library only. Serve the model behind an OpenAI-compatible endpoint, then run the drafter:

```bash
vllm serve Qwen/Qwen2.5-7B-Instruct --max-model-len 4096 --dtype half
export CTR_BASE_URL=http://localhost:8000/v1 CTR_MODEL=Qwen/Qwen2.5-7B-Instruct CTR_HISTORY=6
python3 -m ctr.run --split dev --drafter entry.drafter:draft --name entry
python3 -m ctr.predict_hidden --drafter entry.drafter:draft --maya full
```

`ctr/`, `baselines/`, `data.tgz` and `hidden/` come from the organisers' kit (Apache 2.0, WORK-SELF Ltd). `sweep.sh` reproduces every dev run in WRITEUP.md.
