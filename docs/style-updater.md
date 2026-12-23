# Updating WojAI's SOUL from local mail

The SOUL updater creates a candidate personality document from explicitly
selected local mail archives or dumps.  It is intentionally not a training
pipeline and does not send source content to a remote model.

## Supported inputs

The updater accepts:

* an mbox archive ending in `.mbox`
* individual `.eml` messages
* text, log, JSON, JSONL, HTML, or gzip-compressed text files
* directories containing supported files

Mailman dumps commonly need to be exported or decompressed locally before
processing.  Private mailbox exports should remain outside public releases.

## Generate a candidate

```bash
wojai --update-soul \
  --soul-source /path/to/mbox-archive \
  --soul-source /path/to/mailman-dump \
  --soul-from wojciech@example.com \
  --soul-output SOUL.md.candidate.md
```

Replace the example address with the intended sender's address. Repeat
`--soul-from` for each alias. Matching is case-insensitive and exact against
the single address in the message's `From` header; display names, recipients,
and mbox envelope senders are not used. Missing, malformed, or ambiguous
`From` headers do not match. A header can be forged, so independently verify
the provenance of messages before relying on attribution.

Sender filtering supports `.mbox`, `.eml`, and mbox-formatted `.txt`,
`.text`, `.log`, and `.gz` archives, including Mailman `.txt.gz` exports.
Other file types or unstructured text cannot be reliably attributed and cause
an error rather than being included. If no messages match, no candidate is
written. Without `--soul-from`, all supported source content is analyzed.

The command applies resource limits of 5000 files, 10000 messages, and 500 MB
per invocation.  Quoted replies, common signatures, attachments, and HTML markup
are removed before aggregate measurements are calculated.

The candidate contains only:

* aggregate message, word, sentence, and line counts
* question, exclamation, contraction, courtesy, list, greeting, and signoff
  frequencies
* a short natural-language style description
* human-review and no-impersonation guidance

It never includes source filenames, subjects, sender or recipient addresses,
quoted passages, or private message bodies.

## Review and apply

Read the generated candidate:

```bash
cat SOUL.md.candidate.md
```

Apply it only after authorization and human review:

```bash
wojai --apply-soul --soul-output SOUL.md.candidate.md
```

The apply operation copies the reviewed candidate to `~/.wojai/SOUL.md`,
backing up any existing runtime file to `~/.wojai/SOUL.md.bak`. Use
`--soul-file PATH` to select another target. Generation and application must
be separate commands so a human can review the candidate in between.

## Consent and access controls

Before processing private correspondence, confirm that:

* the source owner authorized analysis
* relevant privacy and employment policies permit it
* local retention and publication rules are understood
* the candidate is reviewed before use or release

Do not commit private source material or generated backups containing private
data to a public repository.
