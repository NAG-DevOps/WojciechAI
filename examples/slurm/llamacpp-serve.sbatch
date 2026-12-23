#!/bin/bash
# Start a loopback-only llama.cpp OpenAI-compatible server in a Slurm job.
# Example submit from a Speed login node:
#   sbatch --partition=pg --gres=gpu:1 \
#     --export=ALL,LLAMA_SERVER=/path/to/llama-server,MODEL=/path/to/model.gguf \
#     examples/slurm/llamacpp-serve.sbatch

#SBATCH --job-name=wojai-llamacpp
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --time=02:00:00
#SBATCH --output=llamacpp-serve-%j.log

set -euo pipefail

LLAMA_SERVER="${LLAMA_SERVER:-llama-server}"
MODEL="${MODEL:-}"

if [[ -z "$MODEL" ]]; then
  echo "Set MODEL=/absolute/path/to/model.gguf with --export." >&2
  exit 64
fi
if ! command -v "$LLAMA_SERVER" >/dev/null 2>&1; then
  echo "llama.cpp server not found: $LLAMA_SERVER" >&2
  exit 127
fi
if [[ ! -f "$MODEL" ]]; then
  echo "GGUF model not found: $MODEL" >&2
  exit 66
fi

echo "Slurm job $SLURM_JOB_ID started on $(hostname)"
echo "Server: http://127.0.0.1:11435"
echo "Forward to this node's loopback using SSH through your login host."
echo "Model: $MODEL"

exec "$LLAMA_SERVER" \
  --host 127.0.0.1 \
  --port 11435 \
  --model "$MODEL"
