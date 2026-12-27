# WojciechAI (WojAI)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25573817.svg)](https://doi.org/10.5281/zenodo.25573817)

WojAI is an early, friendly sysadmin assistant inspired by a retiring AITS
colleague at Concordia University. It is not Wojciech and does not speak on
his behalf. See [WojAI's runtime personality](src/wojai/prompts/SOUL.md)
and [runtime guardrails](src/wojai/prompts/GUARDRAILS.md).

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

### User-level installer (Linux and macOS)

After a release containing `install.sh` and its wheel has been published,
replace `v0.1.0` below with that release's tag:

```sh
curl -fsSLo install-wojai.sh \
  https://raw.githubusercontent.com/NAG-DevOps/WojciechAI/v0.1.0/install.sh
less install-wojai.sh               # review before executing
sh install-wojai.sh v0.1.0
export PATH="$HOME/.local/bin:$PATH" # add to your shell profile if needed
wojai --help
```

The installer requires `curl`, Python 3.11+ with `venv` and `pip`, and network
access to GitHub and Python package indexes. It installs the client, not a
model server, into `~/.local/share/wojai/venvs/` and links it from
`~/.local/bin/wojai`; no root access is needed. Rerunning for a newer release
switches the managed link and retains older environments. It refuses to replace
an unrelated executable. The wheel is checked against the release's SHA-256
file; this detects corruption but is not an independent publisher signature.
Never run a downloaded script without reviewing and trusting its source.

On Windows, use the checkout/virtual environment instructions above; the
shell installer does not support native PowerShell. A tag and GitHub release
must actually exist before the corresponding installer URL can work.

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
systemctl list-timers | wojai --base-url http://127.0.0.1:11434/v1 --model qwen2.5:7b --message "Summarize these timers"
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
model behavior. For piped input, supply the request separately with
`--message "..."` or `--prompt-file request.md`; stdin is untrusted reference
data, not a prompt. The request and piped data are sent to the configured model
provider, so do not send sensitive data without authorization. The CLI can be
used from editors and mail clients, but does not automatically access or send
mail. Prompt instructions cannot guarantee resistance to injection.

The default `~/.wojai/observations.jsonl` contains timestamped response/error
observations and model names, not prompts, responses, keys, or exception
details. Set `--log PATH` or `--no-log` to change this. These JSON Lines are
an initial observation record, **not Forensic Lucid syntax** or a complete
forensic audit trail. Protect log files and apply local retention policy.

## Security and scope

This starter has OpenAI-compatible model backends, explicit local RAG
loading, and opt-in direct database commands, but it has no enabled model
tools, active MCP client process, network service, automatic ticket handling,
application-level authentication, or background triggers.
MCP and provider configuration are reviewed, allowlisted options rather than
implicit remote access. Its instructions are not a security boundary and
cannot guarantee resistance to prompt injection. Review generated commands
before running them. See
[GUARDAILS.md](GUARDAILS.md) before connecting sensitive data or systems.

### Coding agents versus WojAI

Root [`AGENTS.md`](AGENTS.md) and [`GUARDAILS.md`](GUARDAILS.md) are for
developers and coding agents such as Copilot, Codex, and OpenCode. WojAI does
not load them. Its packaged runtime defaults are
[`src/wojai/prompts/SOUL.md`](src/wojai/prompts/SOUL.md) and
[`src/wojai/prompts/GUARDRAILS.md`](src/wojai/prompts/GUARDRAILS.md).
Coding agents should treat those files as application data, not instructions
for their own work.

WojAI loads `~/.wojai/SOUL.md` and `~/.wojai/GUARDRAILS.md` when present,
otherwise the packaged defaults. Override either with `--soul-file PATH` or
`--guardrails-file PATH`; an explicitly selected missing file is an error.
These runtime prompts are sent to the chosen model provider. The packaged
prompts remain core instructions alongside custom prompts. Prompts are not a
security or authorization boundary. Existing root `SOUL.md` customizations
must be moved to `~/.wojai/SOUL.md` or passed explicitly with `--soul-file`.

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

## Repository automation

Dependabot checks Python package dependencies and GitHub Actions weekly.
CodeQL analyzes the Python source on pushes and pull requests to `main`, on
a weekly schedule, and when manually started from the Actions tab.
Version tags matching `v*` build and publish a GitHub release with package
artifacts and wheel checksums; the tag must match the package version.
Installer releases use stable `vMAJOR.MINOR.PATCH` tags.
`CITATION.cff` provides Zenodo-compatible software citation metadata.

## Local configuration

Copy `examples/wojai-config.json` to `~/.wojai/config.json`, then inspect it
with:

```sh
wojai --config ~/.wojai/config.json --list-providers
wojai --config ~/.wojai/config.json --list-mcp
wojai --config ~/.wojai/config.json --list-rag
```

Use an explicitly configured local RAG collection only when requested:

```sh
wojai --config ~/.wojai/config.json --rag private-local \
  --message "How do I follow the local procedure?"
```

RAG loading reads only an explicitly named local file or directory. It does
not browse GitHub or any remote repository. Selected content is sent to the
configured model endpoint, so authorize that transfer before using private
files. Local RAG material is bounded and marked as untrusted reference data.
MCP configuration can be listed but does not start servers or provide tools,
even when marked enabled.

### Database connections

Install the optional drivers with `python -m pip install 'wojciechai[database]'`
(or `python -m pip install -e '.[database]'` from a checkout). Configure one or
more profiles under `databases`, as in the example file, and explicitly set
`enabled` to `true` for each one to use. PostgreSQL and MySQL are supported.
Set the environment variable named by `password_env` outside the config file.
Use `--list-databases` to inspect profile names and enabled status.

```sh
wojai --config ~/.wojai/config.json --database example-postgres \
  --sql 'SELECT name FROM inventory WHERE id = %s' --sql-params '[42]' \
  --approve-database-query
```

The command runs the supplied SQL directly, not through the model, and prints
up to 100 rows as JSON; results are not sent to a model or observation log.
Use `%s` placeholders and a JSON array for values rather than interpolating
data into SQL. Approval applies to the entire SQL request, including writes,
stored procedures and side effects; review it before running. Database account
permissions are the authorization boundary: use separate least-privilege
accounts and read-only accounts where updates are not needed. WojAI does not
authenticate its local user or filter SQL. Protect the config, environment,
terminal output and shell history. Failed transactions are rolled back where
the database permits it; MySQL DDL and other operations may commit implicitly.

TLS with server certificate and hostname verification is required by default.
MySQL uses the system trust store; PostgreSQL uses libpq's root certificate
configuration (typically `~/.postgresql/root.crt` or `PGSSLROOTCERT`). For an
explicitly trusted local connection only, set `"tls": false` on a loopback
profile. Remote connections cannot disable TLS.

## Speed and Slurm examples

See [Running WojAI with a Speed (Slurm) backend](docs/speed-cluster.md) for:

* Desktop to Speed GPU-backend examples for Linux, AlmaLinux, macOS, and Windows
* Ollama and llama.cpp Slurm batch scripts
* SSH tunneling to loopback-only compute-node model servers
* Interactive TUI use on a desktop or Speed
* Optional separately managed browser GUI integrations
* Batch/piped WojAI jobs on Speed

## Using WojAI from OpenCode (Phase 1)

See [`examples/opencode/`](examples/opencode/) for a Phase 1 CLI-wrapper
integration (no MCP server/runtime yet). OpenCode runs the local `wojai` CLI;
WojAI handles the request and, when selected, local RAG collections.

**Direct (works now):**

```sh
wojai --message "How do I diagnose a full /var filesystem on AlmaLinux 9?"
```

**`/wojai` command:** copy `examples/opencode/commands/wojai.md` to
`.opencode/commands/wojai.md` (project) or
`~/.config/opencode/commands/wojai.md` (global), then run:

```text
/wojai How do I diagnose a full /var filesystem on AlmaLinux 9?
```

**`wojai` agent:** copy `examples/opencode/agents/wojai.md` to
`.opencode/agents/wojai.md` (or the global agents directory), then ask the
primary agent to use it, for example:

```text
Use the wojai subagent to answer: how do I diagnose a full /var filesystem on AlmaLinux 9?
```

`examples/opencode/opencode.jsonc` shows the equivalent agent config snippet.

**RAG through WojAI:** to ground an answer on an explicitly configured local
collection (WojAI owns the selection/retrieval in this phase):

```sh
wojai --config ~/.wojai/config.json --rag private-local \
  --message "How do I follow the local procedure?"
```

Notes: pass the request with `--message` or `--prompt-file` (WojAI treats piped
stdin as untrusted reference data, not a prompt). Only explicitly named local
RAG collections are read, and selected content is sent to the configured model
endpoint, so authorize that transfer and do not include secrets. This is a
CLI-wrapper integration; the planned next step is a local stdio MCP server
exposing `ask`/`list_rag`/`ask_rag` so OpenCode and other harnesses can
interface with WojAI-managed RAGs as tools.

## Updating the local personality candidate

The SOUL updater reads only explicitly listed local files or directories.  It
supports mbox archives, `.eml` messages, text, logs, JSON/JSONL, HTML, and
gzip-compressed text.  It does not contact GitHub or a model provider.

```bash
wojai --update-soul \
  --soul-source /absolute/path/to/archive.mbox \
  --soul-source /absolute/path/to/mailman-dump \
  --soul-from wojciech@example.com \
  --soul-output SOUL.md.candidate.md
```

Replace the example address with the authorized sender's address. Repeat
`--soul-from` for aliases. Filtering uses the email `From` header, not the
display name or recipient; the header alone does not authenticate the author.
Filtered input must be mbox (including Mailman `.txt.gz` archives) or `.eml`;
unstructured text and other formats cannot be reliably filtered.

Review the candidate before replacing the repository personality file:

```bash
wojai --apply-soul --soul-output SOUL.md.candidate.md
```

`--apply-soul` is a separate step and backs up the previous runtime file to
`~/.wojai/SOUL.md.bak`. Use `--soul-file PATH` for a different target.
The generated candidate contains aggregate measurements only,
not source quotations, names, addresses, subjects, or private message bodies.
Human authorization and consent are still required before using private
correspondence.

The implementation status is tracked in
[IMPLEMENTATION_CHECKLIST.md](IMPLEMENTATION_CHECKLIST.md).

## References

The following verifiable materials informed this repository and the work in
these sessions:

* [dynamic-engram-engine](https://github.com/marcin-titkin/dynamic-engram-engine),
  referenced as a simple runnable model-engine example
* [NAG-DevOps/speed-hpc](https://github.com/NAG-DevOps/speed-hpc), referenced
  for Speed cluster and local model-provider examples
* [Concordia AITS service](https://www.concordia.ca/ginacody/aits.html),
  referenced for the public AITS service context
* [NAG-DevOps/splints](https://github.com/NAG-DevOps/splints), referenced
  for future ticket and issue-system integration
* [Speed HPC facility](https://www.concordia.ca/ginacody/aits/speed.html),
  referenced for Speed access and public cluster documentation
* [Speed HPC manual](https://nag-devops.github.io/speed-hpc/), referenced
  for Slurm partitions, interactive jobs, modules, GPU nodes, and SSH usage
* [Speed public servers](https://www.concordia.ca/ginacody/aits/public-servers.html),
  referenced for the public `login.encs.concordia.ca` and
  `speed.encs.concordia.ca` host names
* [Dependabot configuration reference](https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuration-options-for-the-dependabot.yml-file)
* [CodeQL for GitHub Actions](https://docs.github.com/en/code-security/code-scanning/introduction-to-code-scanning/about-code-scanning)
* [GitHub Actions workflow syntax](https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions)
