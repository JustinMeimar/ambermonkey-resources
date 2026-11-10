#!/usr/bin/env bash
# Build the artifact image (cached after the first time) and run the evaluation.
# Edit scripts/repetitions.json to set each experiment's repetition count.
# Arguments go to scripts/run.py: --list, --only EXPERIMENT, --n=N, --resume RUN.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
docker build -t ambermonkey-artifact .
results_dir="${AMBERMONKEY_RESULTS_DIR:-$PWD/results}"
mkdir -p -- "$results_dir"
results_dir="$(cd -- "$results_dir" && pwd)"
# PERFMON lets 7-5-indirection-overhead read hardware counters inside the container.
exec docker run --rm --init --shm-size=2g --cap-add PERFMON \
    --mount "type=bind,src=$results_dir,dst=/results" \
    --mount "type=bind,src=$PWD/scripts/repetitions.json,dst=/config/repetitions.json,readonly" \
    ambermonkey-artifact --repetitions /config/repetitions.json "$@"
