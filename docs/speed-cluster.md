# Running WojAI with a Speed (Slurm) backend

This guide separates the **WojAI client** from the **OpenAI-compatible model
server**.  Both a local desktop and Speed can run the client; the model server
can run in a Slurm batch or interactive job.

The public Speed examples use `speed.encs.concordia.ca` and the Slurm partitions
listed by `sinfo`.  Partition names and software modules vary by account and
time.  The examples below use `pg` as a conventional GPU partition and are not
a substitute for checking live allocation access.

## Before using Speed

1. Request and verify access to Speed.
2. Confirm your login host and account with `sacctmgr` or Speed support.
3. Confirm available partitions and GPU constraints:

   ```bash
   sinfo -h -o "%P %G %N"
   squeue -u "$USER"
   ```

4. Use the module system or your own environment for Ollama or llama.cpp.
   Pre-stage the chosen model in Ollama's configured model storage. Downloads
   require separate authorization and sufficient storage.
5. Keep the model server bound to loopback.  Slurm nodes should not expose it
   directly to the Internet.

## Example A: desktop client, Ollama on Speed

### 1. Submit an Ollama server job on Speed

Copy `examples/slurm/ollama-serve.sbatch` to Speed and submit it:

```bash
ssh "$USER@speed.encs.concordia.ca"

# Change to your existing WojAI checkout on Speed.
cd /path/to/WojciechAI
sbatch --partition=pg --gres=gpu:1 --export=ALL,MODEL=qwen2.5:7b \
  examples/slurm/ollama-serve.sbatch
```

For a partition that does not accept `--gres=gpu:1`, first choose a valid GPU
constraint from `sinfo -o "%P %G"` and replace the submit option.

Watch the allocation and read its log:

```bash
squeue -u "$USER"
JOB_ID=12345 # Replace with the ID printed by sbatch.
tail -f "ollama-serve-${JOB_ID}.log"
```

The log prints the compute-node name and loopback port.  The script binds
Ollama to `127.0.0.1:11434` so SSH is the only supported route from outside.

### 2. Forward that loopback port to the desktop

Linux and AlmaLinux, when `speed.encs.concordia.ca` is reachable directly:

```bash
JOB_NODE=speed-XX
ssh -J "$USER@speed.encs.concordia.ca" \
  -N -L "11434:127.0.0.1:11434" "$USER@$JOB_NODE"
```

macOS uses the same OpenSSH command.  Windows users can run the command in
PowerShell or Windows Terminal if OpenSSH is installed:

```powershell
ssh.exe -J "SPEED_USER@speed.encs.concordia.ca" `
  -N -L "11434:127.0.0.1:11434" "SPEED_USER@speed-XX"
```

Replace `speed-XX` and `SPEED_USER` with your allocated node and Speed account.
The compute node must permit SSH for your allocation; ask Speed support for
an approved alternative if it does not. Leave the tunnel running while using
WojAI. If reaching Speed requires another jump host, specify both:

```bash
ssh -J "$USER@login.encs.concordia.ca,$USER@speed.encs.concordia.ca" \
  -N -L "11434:127.0.0.1:11434" "$USER@$JOB_NODE"
```

### 3. Run the TUI from the desktop

From a WojAI checkout on Linux, macOS, or Windows:

```bash
python -m venv .venv
. .venv/bin/activate                 # Linux/macOS
# Windows PowerShell: .\.venv\Scripts\Activate.ps1

python -m pip install -e .
wojai --base-url http://127.0.0.1:11434/v1 \
  --model qwen2.5:7b
```

Non-interactive TUI/piped use:

```bash
printf 'Explain systemd timers\n' |
  wojai --base-url http://127.0.0.1:11434/v1 \
    --model qwen2.5:7b
```

This TUI is also safe to launch from VS Code or a remote terminal.

### 4. Optional browser GUI

WojAI does not currently ship a graphical application.  The supported local
path is to run a separately installed and authorized OpenAI-compatible chat UI
and point it at `http://127.0.0.1:11434/v1`.  A browser GUI is only as private
as the chat UI and endpoint; do not add private local data unless approved.

One SSH tunnel can be reused for a GUI installed on the desktop:

```text
Desktop browser -> separately installed chat UI -> local port 11434
OpenSSH -> Speed login -> Speed compute node loopback -> Ollama
```

LibreChat, Open WebUI, or a future WojAI GUI can use the Ollama endpoint or
the `/v1` compatibility API.  They are not enabled or authenticated by this
starter repository.

## Example B: desktop client, llama.cpp on Speed

Submit `examples/slurm/llamacpp-serve.sbatch` after setting the live module,
binary, model, and partition values:

```bash
sbatch --partition=pg --gres=gpu:1 \
  --export=ALL,LLAMA_SERVER=/path/to/llama-server,MODEL=/path/to/model.gguf \
  examples/slurm/llamacpp-serve.sbatch
```

The script binds llama.cpp to `127.0.0.1:11435`.  Forward that port with the
same SSH pattern:

```bash
ssh -J "$USER@speed.encs.concordia.ca" \
  -N -L "11435:127.0.0.1:11435" "$USER@JOB_NODE"
```

Then run WojAI:

```bash
wojai --base-url http://127.0.0.1:11435/v1 \
  --model local-gguf
```

Use the exact model name accepted by the server.  A GGUF filename is not always
the server's `model` name.

## Example C: both client and backend on Speed

Allocate an interactive CPU or GPU session:

```bash
salloc --partition=pg --gres=gpu:1 --time=01:00:00
srun --pty bash
```

Inside the allocation, start the batch script or an approved model server:

```bash
OLLAMA_HOST=127.0.0.1:11434 ollama serve
# In another shell on the same compute node:
wojai --base-url http://127.0.0.1:11434/v1 \
  --model qwen2.5:7b
```

For graphical access, use VS Code Remote SSH or a supported X11 session
from Speed instead of installing an agent GUI on the login node.  Do not run
model servers or long-running jobs on the login node.

## Example D: batch/piped client jobs on Speed

When a model server and WojAI run on the same node in a Slurm allocation,
use loopback. Run this from the allocated compute node, not the login node:

```bash
OLLAMA_HOST=127.0.0.1:11434 ollama serve &
OLLAMA_PID=$!
trap 'kill "$OLLAMA_PID" 2>/dev/null || true' EXIT

for i in $(seq 1 60); do
  curl --fail --silent http://127.0.0.1:11434/api/tags >/dev/null && break
  sleep 2
done
curl --fail --silent http://127.0.0.1:11434/api/tags >/dev/null || exit 1

printf 'List disk cleanup risks\n' |
  wojai --base-url http://127.0.0.1:11434/v1 \
    --model qwen2.5:7b
```

This pattern is for a dedicated interactive allocation or an experimentally
coordinated job.  Production batch jobs should use one Slurm script with
explicit cleanup and cancellation traps.

## Stopping jobs

```bash
squeue -u "$USER"
scancel <JOB_ID>
```

Stop the desktop SSH tunnel with `Ctrl+C`.  The local config should remain:

```json
{
  "providers": {
    "speed-ollama": {
      "base_url": "http://127.0.0.1:11434/v1",
      "default_model": "qwen2.5:7b"
    }
  }
}
```

Use it with:

```bash
wojai --config ~/.wojai/config.json --provider speed-ollama
```
