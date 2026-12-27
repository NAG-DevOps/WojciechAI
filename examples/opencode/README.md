# OpenCode integration (Phase 1: CLI wrapper)

This directory shows how to use WojAI from [OpenCode](https://opencode.ai/)
without adding a WojAI MCP server or runtime integration yet.

WojAI remains a local CLI. OpenCode invokes it via the shell; WojAI handles the
request (and, when selected, local RAG collections) and returns the answer.

## Prerequisites

- `wojai` installed and on `PATH` (`wojai --help` works).
- For the default Hugging Face backend, `HF_TOKEN` is set. For a local/backend
  provider, configure `--base-url`/`--model` or `~/.wojai/config.json`.
- For RAG, create `~/.wojai/config.json` with the collections you want to expose
  (see `examples/wojai-config.json`) and only enable/select collections you are
  authorized to send to the configured model endpoint.

## Option A: run WojAI directly (works now)

From an OpenCode session, ask the agent to run:

```sh
wojai --message "How do I diagnose a full /var filesystem on AlmaLinux 9?"
```

With an explicitly selected local RAG collection:

```sh
wojai --config ~/.wojai/config.json --rag private-local \
  --message "How do I follow the local procedure?"
```

Important: pass the request with `--message` (or `--prompt-file`). Piped stdin is
treated as untrusted reference data by WojAI and is not accepted as the prompt
on its own.

## Option B: /wojai command

Copy `commands/wojai.md` to your project or global OpenCode commands directory:

```sh
mkdir -p .opencode/commands
cp examples/opencode/commands/wojai.md .opencode/commands/wojai.md
# or globally: ~/.config/opencode/commands/wojai.md
```

Then run:

```text
/wojai How do I diagnose a full /var filesystem on AlmaLinux 9?
```

The command expands to a prompt that instructs the agent to run `wojai` safely
(request passed as `--message`, not interpolated into a shell block).

## Option C: wojai agent

Copy `agents/wojai.md` to your project or global OpenCode agents directory:

```sh
mkdir -p .opencode/agents
cp examples/opencode/agents/wojai.md .opencode/agents/wojai.md
# or globally: ~/.config/opencode/agents/wojai.md
```

Then ask the primary agent to use it:

```text
Use the wojai subagent to answer: how do I diagnose a full /var filesystem on AlmaLinux 9?
```

You can also select/configure agents through OpenCode's normal agent UI/config
(see the OpenCode agents docs for the exact invocation/mention UX in your
version).

## RAG through WojAI

WojAI owns the local RAG selection in this phase. To ground an answer on a
configured collection, tell the agent/command which collection name to use; it
should run:

```sh
wojai --config ~/.wojai/config.json --rag <collection-name> --message "..."
```

Only explicitly named, local collections are read. Selected content is sent to
the configured model endpoint, so authorize that transfer before using private
files. Do not pass secrets in the message.

## Limits / next phase

- This is a shell/CLI integration, not an OpenCode runtime/plugin integration.
- WojAI has no MCP server yet; when added, an MCP tool (`ask` / `list_rag` /
  `ask_rag`) is the preferred way to expose WojAI (and its future indexed RAG)
  to OpenCode and other harnesses.
- WojAI has no model tool-calling runtime and no authorized system-modifying
  tools. Review any commands it suggests before running them.
