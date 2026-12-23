# WojciechAI (WojAI)

WojAI is an early, friendly sysadmin assistant inspired by a retiring AITS
colleague at Concordia University. It is not Wojciech and does not speak on
his behalf. See [SOUL.md](SOUL.md) and [GUARDAILS.md](GUARDAILS.md).

## Quick start

Python 3.11+ is required on Linux, macOS, or Windows. In a checkout:

```sh
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -e .
export HF_TOKEN="your-token"       # Windows PowerShell: $env:HF_TOKEN = "your-token"
wojai --message "How can I diagnose a full Linux filesystem?"
wojai                              # interactive; /model NAME or /quit
```

By default requests go to the Hugging Face inference router using
`Qwen/Qwen2.5-7B-Instruct`. An account, token, provider availability, model
access, and possibly billing are required; choose another supported model
with `--model`. Model availability can change. Nothing is downloaded or run
locally by this default. Never send private material to a provider without
authorization. Prompts and conversation history are sent to the selected
endpoint.

An OpenAI-compatible local Ollama or llama.cpp server can be used instead:

```sh
wojai --base-url http://127.0.0.1:11434/v1 --model qwen2.5:7b
echo "Explain systemd timers" | wojai --base-url http://127.0.0.1:11434/v1 --model qwen2.5:7b
```

Start the server and make the model available first. For a provider requiring
a key, set `WOJAI_API_KEY`; `HF_TOKEN` is sent only to the default Hugging
Face endpoint. `WOJAI_BASE_URL` and `WOJAI_MODEL` provide defaults for the
corresponding flags. Remote endpoints require HTTPS; HTTP is restricted to
loopback. For a model server on the Speed cluster, use an authenticated SSH
local port forward to its loopback-bound port, then point WojAI at the local
forwarded `/v1` URL. Follow your cluster's access and data policies.

`--verbosity brief|info|debug` controls the requested response detail;
`info` is the default. Interactive history is kept in memory until exit and
continues after `/model`. This is a prompt preference, not a guarantee of
model behavior. The CLI accepts piped input, so it can be used from editors
and mail clients, but it does not automatically access or send mail.

The default `~/.wojai/observations.jsonl` contains timestamped response/error
observations and model names, not prompts, responses, keys, or exception
details. Set `--log PATH` or `--no-log` to change this. These JSON Lines are
an initial observation record, **not Forensic Lucid syntax** or a complete
forensic audit trail. Protect log files and apply local retention policy.

## Security and scope

This starter has no tools, MCP clients, retrieval, network service, automatic
ticket handling, authentication, or background triggers. Its instructions
are not a security boundary and cannot guarantee resistance to prompt
injection. Review generated commands before running them. See
[GUARDAILS.md](GUARDAILS.md) before connecting sensitive data or systems.

Planned work, not yet implemented:

* Authorized tool calling and MCP; Linux, Windows and macOS integrations;
  app/TUI and configuration templates for Hermes, LibreChat, OpenCode, Codex,
  Claude and other harnesses/providers.
* Private RT/Jira/GitHub/Forgejo ticket and issue integrations through
  splints, including authorized mentions and Perl, PHP, JavaScript and Rust
  APIs; Sieve-triggered mail workflows and code reviews.
* Multiple independently updateable public/private RAG collections,
  including pgvector, public NAG-DevOps/Speed and AITS information, and
  consented private mail, Mailman, RT and wiki sources. Private data must
  never be included in public releases. User-defined collections and
  Hugging Face model fine-tuning are future work.
* Opt-in frontier-provider offloading, Forensic Lucid output, offline and
  release pipelines, public RAG publishing, and Zenodo DOI integration.

Private correspondence and personality training require consent, access
controls, provenance and retention policies before any ingestion or release.
No training or model publication is performed by this starter.

## Development

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

Tests use a fake model and do not require a model server or token. CI runs
these tests on GitHub; the same command can run offline after dependencies
are installed.
