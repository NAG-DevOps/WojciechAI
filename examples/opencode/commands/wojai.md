---
description: Ask WojAI (friendly sysadmin assistant) a question
agent: build
---

Use the local `wojai` CLI to answer the following request. Do not guess the
answer yourself before running WojAI unless `wojai` is unavailable.

Request:
$ARGUMENTS

Rules:
- Run WojAI with the request passed as a single message argument (quote it):
  `wojai --message "<request>"`
- Do NOT pipe the request into wojai and do NOT place the request inside a `!` shell block.
  (WojAI treats piped stdin as untrusted reference data, not a prompt.)
- If the user names a WojAI RAG collection, include `--config ~/.wojai/config.json --rag <name>`
  (only for explicitly authorized local collections; RAG content is sent to the configured model endpoint).
- If the user specifies a model/base URL/provider config, pass the corresponding wojai flags.
- Do not include secrets, tokens, or private data in the command unless the user explicitly authorized it.
- Return WojAI's answer, then briefly note any commands that should be reviewed before running.
