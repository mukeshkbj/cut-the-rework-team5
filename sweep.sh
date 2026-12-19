#!/bin/sh
set -e
export CTR_BASE_URL=${CTR_BASE_URL:-http://localhost:11434/v1} CTR_MODEL=${CTR_MODEL:-qwen2.5:7b-instruct}
GPU=${GPU:-none}
for arm in full on off; do
  CTR_HISTORY=6 python3 -m ctr.run --split dev --drafter entry.drafter:draft --name entry-h6-$arm --maya $arm --gpu $GPU
done
for h in 1 2 3 12; do
  CTR_HISTORY=$h python3 -m ctr.run --split dev --drafter entry.drafter:draft --name entry-h$h-full --gpu $GPU
done
python3 -m ctr.run --split dev --drafter baselines.maya_staffing:draft --name maya-start
