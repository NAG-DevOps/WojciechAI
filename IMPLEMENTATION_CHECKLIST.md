# WojAI Implementation Checklist

This checklist separates implemented starter capabilities from work that still
requires product decisions, credentials, private infrastructure, or consent.
It avoids claiming access to private GitHub repositories or local private data.
Checked automation and deployment items describe repository configuration;
GitHub enablement, publication, and live cluster access require deployment.

## Finished

- [x] Python LangGraph conversational CLI foundation
- [x] Friendly, solution-oriented, customer-centric personality guidance
- [x] Separate coding-agent instructions in root `AGENTS.md` and `GUARDAILS.md`
- [x] Packaged WojAI runtime SOUL and guardrails, with user-local overrides
- [x] Default `info` verbosity plus `brief` and `debug` modes
- [x] Hugging Face and OpenAI-compatible model backends
- [x] `--model`, `/model`, `--base-url`, environment model defaults
- [x] HTTPS-only remote endpoints and loopback-only HTTP
- [x] Provider, MCP, RAG, and frontier configuration file schema
- [x] `--list-providers`, `--list-mcp`, and `--list-rag` options
- [x] Repeated `--rag NAME` local file/directory loading
- [x] Bounded RAG loading with private/public visibility metadata
- [x] Explicit opt-in RAG data marked as untrusted reference material
- [x] Content-free JSON observation logging
- [x] Optional content-free Forensic Lucid-style observation lines
- [x] Piped input for editors and mail clients
- [x] Offline unit test suite
- [x] GitHub Actions test workflow
- [x] Dependabot for Python and GitHub Actions dependencies
- [x] CodeQL analysis for Python
- [x] Tag-triggered GitHub package build and release workflow
- [x] Linux/macOS curl-downloadable user installer for versioned release wheels
- [x] `CITATION.cff` metadata for Zenodo-compatible citation
- [x] Example local provider, RAG, and MCP configuration
- [x] Documented desktop-to-Speed and Speed-to-Speed Slurm examples
- [x] Ollama and llama.cpp loopback-only Slurm server scripts
- [x] Local-only SOUL updater for mbox, eml, text, Mailman dump, JSON, HTML, and gzip sources
- [x] Aggregate-only SOUL candidate generation, sender filtering, and separate review/apply steps

## Partially finished

- [ ] Forensic Lucid output: formatting exists, but formal Forensic Lucid
      syntax and a complete forensic audit model are not implemented
- [ ] MCP: validated configuration and review boundaries exist, but no MCP
      process client or tool invocation runtime exists
- [ ] Harness and app integrations: a local JSON example exists, but dedicated
      Hermes, LibreChat, OpenCode, Claude, Codex, and Ollama adapters are absent.
      Phase 1 OpenCode CLI-wrapper example exists (`examples/opencode/`: command/agent
      that runs `wojai --message ...`, including `--rag` selection)
- [ ] RAG: explicit local file/directory loading exists, but pgvector,
      embeddings, indexing, incremental updates, and collection management do
      not
- [ ] Frontier-provider offloading: configuration fields exist, but no provider
      runtime or opt-in policy implementation exists
- [ ] Installer: native Windows support and a published release remain pending
- [ ] GUI: examples reference separately managed clients; WojAI has no GUI
- [ ] Cluster examples: live Speed/Slurm, SSH access, models, and GPU execution
      have not been verified in this environment

## Unfinished

- [ ] Linux, Windows, and macOS tool integrations
- [ ] Authorized LangGraph tool calling and MCP tool execution
- [ ] Private RT, Jira, GitHub, and Forgejo ticket/issue integrations
- [ ] Authorized mention handling for `@WojAI` and `@WojciechAI`
- [ ] Perl, PHP, JavaScript, and Rust ticket API integrations
- [ ] splints integration beyond references and future configuration
- [ ] Sieve-triggered mail automation and automated mailing-list code reviews
- [ ] Vim, Alpine, and generic mail-client workflows that access private mail
- [ ] Private mbox, Mailman, RT, wiki, and correspondence ingestion for RAG
      and knowledge retrieval
- [ ] Consent, provenance, retention, and access-control enforcement for
      private personality or knowledge sources
- [ ] Public/private RAG publishing and independent collection updates
- [ ] User-contributed RAG collections
- [ ] Hugging Face fine-tuning and BERT/small-model training
- [ ] OpenCode runtime integration (Phase 1: command/agent CLI wrapper example in `examples/opencode/`; MCP server/plugin runtime not implemented)
- [ ] Rust API wrapper
- [x] Zenodo DOI created (concept DOI: 10.5281/zenodo.25573817)
- [x] Release-to-Zenodo automation (happens automatically on release publishing)
- [ ] A real public RAG release pipeline
- [ ] Full public NAG-DevOps and Concordia AITS knowledge indexing

## Deliberate boundaries

Private data and private GitHub content are not accessed automatically.
They require an explicit local path or an authorized future integration,
plus the applicable consent and access controls.
