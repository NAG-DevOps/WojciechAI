#!/bin/bash
# Start a loopback-only Ollama OpenAI-compatible server in a Slurm job.
# Submit from a Speed login node, for example:
#   sbatch --partition=pg --gres=gpu:1 --export=ALL,MODEL=qwen2.5:7b \
#     examples/slurm/ollama-serve.sbatch

#SBATCH --job-name=wojai-ollama
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --time=02:00:00
#SBATCH --output=ollama-serve-%j.log

set -euo pipefail

MODEL="${MODEL:-qwen2.5:7b}"
export OLLAMA_HOST="127.0.0.1:11434"

if ! command -v ollama >/dev/null 2>&1; then
  echo "ollama is not in PATH; load the approved module or activate your environment." >&2
  exit 127
fi

echo "Slurm job $SLURM_JOB_ID started on $(hostname)"
echo "Server: http://127.0.0.1:11434"
echo "Forward to this node's loopback using SSH through your login host."
echo "Model: $MODEL"

# The model must already be present in Ollama's configured model storage.
ollama serve &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in $(seq 1 60); do
  if OLLAMA_HOST="$OLLAMA_HOST" ollama list >/dev/null 2>&1; then
    break
  fi
  if ! kill -0 "$server_pid" 2>/dev/null; then
    echo "Ollama server exited before becoming ready." >&2
    exit 1
  fi
  sleep 2
done
if ! OLLAMA_HOST="$OLLAMA_HOST" ollama show "$MODEL" >/dev/null; then
  echo "Server is not ready or model is unavailable: $MODEL" >&2
  exit 1
fi
echo "Ollama is ready."
wait "$server_pid"
