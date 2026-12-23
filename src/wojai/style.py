"""Infer a human-reviewable communication style profile from local mail files.

This module intentionally produces aggregate style observations, not quotations,
vocabularies, names, addresses, or source passages.  Private source content stays
on the local machine and is never included in the generated personality draft.
"""

from email import policy
from email.parser import BytesFeedParser, BytesParser
from email.utils import getaddresses
from html.parser import HTMLParser
from dataclasses import dataclass
from pathlib import Path
import gzip
import json
import mailbox
import re
import shutil
import textwrap


SUPPORTED_SUFFIXES = {
    ".eml", ".mbox", ".txt", ".text", ".log", ".json", ".jsonl",
    ".html", ".htm", ".gz",
}
MAX_FILES = 5000
MAX_MESSAGES = 10000
MAX_SOURCE_BYTES = 500 * 1024 * 1024
MAX_BODY_CHARS = 100000


class _HTMLText(HTMLParser):
    """Collect visible text while discarding HTML markup."""

    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


@dataclass
class StyleProfile:
    """Aggregate, non-content-bearing style measurements."""

    message_count: int
    word_count: int
    average_sentence_words: float
    average_line_words: float
    question_ratio: float
    exclamation_ratio: float
    contraction_ratio: float
    first_person_ratio: float
    courtesy_ratio: float
    list_ratio: float
    greeting_ratio: float
    signoff_ratio: float


def _html_to_text(value):
    parser = _HTMLText()
    parser.feed(value)
    return " ".join(parser.parts)


def _decode_payload(message):
    """Decode a plain-text or HTML email body without using attachments."""
    if message.is_multipart():
        for part in message.walk():
            if part.get_content_maintype() == "multipart":
                continue
            if part.get_filename():
                continue
            if part.get_content_type() not in ("text/plain", "text/html"):
                continue
            payload = part.get_payload(decode=True)
            if payload is None:
                continue
            charset = part.get_content_charset() or "utf-8"
            try:
                text = payload.decode(charset, errors="replace")
            except LookupError:
                text = payload.decode("utf-8", errors="replace")
            if part.get_content_type() == "text/html":
                text = _html_to_text(text)
            if text.strip():
                return text
        return ""

    payload = message.get_payload(decode=True)
    if payload is None:
        payload = message.get_payload()
    if isinstance(payload, bytes):
        charset = message.get_content_charset() or "utf-8"
        try:
            text = payload.decode(charset, errors="replace")
        except LookupError:
            text = payload.decode("utf-8", errors="replace")
    else:
        text = str(payload)
    if message.get_content_type() == "text/html":
        text = _html_to_text(text)
    return text


def _strip_quotes_and_signature(text):
    """Remove common quoted replies and signature blocks before measuring style."""
    retained = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            retained.append("")
            continue
        if stripped.startswith(">"):
            continue
        if re.match(r"^on .+ wrote:$", stripped, re.I):
            continue
        if stripped in ("--", "-- "):
            break
        if re.match(r"^_{3,}$|^-{3,}$", stripped):
            break
        retained.append(line)
    return "\n".join(retained)


def _extract_plain_payload(path):
    suffix = path.suffix.lower()
    if suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as stream:
            return stream.read(MAX_BODY_CHARS)
    if suffix in (".html", ".htm"):
        return _html_to_text(path.read_text(encoding="utf-8", errors="replace"))
    if suffix in (".json", ".jsonl"):
        value = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        if isinstance(value, str):
            return value
        return " ".join(
            str(item)
            for item in _flatten_strings(value)
            if isinstance(item, str)
        )
    return path.read_text(encoding="utf-8", errors="replace")[:MAX_BODY_CHARS]


def _flatten_strings(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from _flatten_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _flatten_strings(item)
    elif isinstance(value, str):
        yield value


def iter_source_files(source_paths):
    """Yield bounded, local source files without following directory symlinks."""
    yielded = 0
    total_bytes = 0
    for source_text in source_paths:
        source = Path(source_text).expanduser()
        if not source.exists():
            raise ValueError(f"Style source does not exist: {source}")
        if source.is_symlink():
            continue
        if source.is_file():
            candidates = [source]
        elif source.is_dir():
            candidates = (
                path
                for path in source.rglob("*")
                if path.is_file() and not path.is_symlink()
            )
        else:
            raise ValueError(f"Style source is not a file or directory: {source}")

        for path in candidates:
            if path.suffix.lower() not in SUPPORTED_SUFFIXES:
                continue
            size = path.stat().st_size
            if total_bytes + size > MAX_SOURCE_BYTES:
                raise ValueError("Local style sources exceed the 500 MB safety limit.")
            total_bytes += size
            yielded += 1
            if yielded > MAX_FILES:
                raise ValueError("Style source contains more than 5000 supported files.")
            yield path


def _sender_addresses(values):
    """Validate exact mailbox addresses supplied by the user."""
    addresses = set()
    for value in values:
        if not re.fullmatch(r"[^\s@<>(),;:]+@[^\s@<>(),;:]+", value):
            raise ValueError("--soul-from requires an email address, not a name or pattern.")
        addresses.add(value.casefold())
    return addresses


def _matches_sender(message, addresses):
    headers = message.get_all("From", [])
    if len(headers) != 1 or getattr(headers[0], "defects", ()):
        return False
    parsed = getaddresses([str(headers[0])])
    return len(parsed) == 1 and parsed[0][1].casefold() in addresses


def _iter_mbox_stream(stream):
    """Read an mbox stream, including compressed Mailman archives."""
    parser = None
    total = 0
    for line in stream:
        total += len(line)
        if total > MAX_SOURCE_BYTES:
            raise ValueError("Decompressed mail archive exceeds the 500 MB safety limit.")
        if line.startswith(b"From "):
            if parser is not None:
                yield parser.close()
            parser = BytesFeedParser(policy=policy.default)
        elif parser is not None:
            parser.feed(line)
        else:
            raise ValueError("Sender filtering requires an mbox archive or an .eml file.")
    if parser is not None:
        yield parser.close()


def extract_bodies(source_paths, senders=()):
    """Extract message bodies from mbox, eml, Mailman dumps, and text files."""
    messages = []
    addresses = _sender_addresses(senders)
    for path in iter_source_files(source_paths):
        try:
            if path.suffix.lower() == ".mbox":
                box = mailbox.mbox(str(path), create=False)
                try:
                    for message in box:
                        if not addresses or _matches_sender(message, addresses):
                            messages.append(_decode_payload(message))
                        if len(messages) >= MAX_MESSAGES:
                            return messages
                finally:
                    box.close()
                continue

            if path.suffix.lower() == ".eml":
                with path.open("rb") as stream:
                    message = BytesParser(policy=policy.default).parse(stream)
                if not addresses or _matches_sender(message, addresses):
                    messages.append(_decode_payload(message))
            elif addresses:
                if path.suffix.lower() not in (".gz", ".txt", ".text", ".log"):
                    raise ValueError(
                        f"Cannot filter sender in {path}: use mbox or .eml sources."
                    )
                opener = gzip.open if path.suffix.lower() == ".gz" else open
                with opener(path, "rb") as stream:
                    for message in _iter_mbox_stream(stream):
                        if _matches_sender(message, addresses):
                            messages.append(_decode_payload(message))
                        if len(messages) >= MAX_MESSAGES:
                            return messages
            else:
                messages.append(_extract_plain_payload(path))
        except (OSError, json.JSONDecodeError, mailbox.Error) as exc:
            raise ValueError(f"Could not read style source {path}: {exc}") from exc
        if len(messages) >= MAX_MESSAGES:
            break
    return messages


def analyze_style(source_paths, senders=()):
    """Build aggregate style measurements from explicitly selected local sources."""
    bodies = [_strip_quotes_and_signature(body) for body in extract_bodies(source_paths, senders)]
    bodies = [body for body in bodies if body.strip()]
    if not bodies:
        if senders:
            raise ValueError("No readable messages matched the requested sender address(es).")
        raise ValueError("No readable message bodies were found in the style sources.")

    text = "\n".join(bodies)
    words = re.findall(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?", text)
    sentences = re.split(r"[.!?]+(?:\s+|$)", text)
    sentences = [sentence.strip() for sentence in sentences if sentence.strip()]
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    message_count = len(bodies)

    sentence_words = sum(len(re.findall(r"\b[A-Za-z0-9]+(?:'[A-Za-z]+)?\b", s)) for s in sentences)
    line_words = sum(len(re.findall(r"\b[A-Za-z0-9]+(?:'[A-Za-z]+)?\b", line)) for line in lines)
    lower = text.lower()

    def ratio(pattern):
        count = len(re.findall(pattern, lower))
        return count / max(message_count, 1)

    return StyleProfile(
        message_count=message_count,
        word_count=len(words),
        average_sentence_words=round(sentence_words / max(len(sentences), 1), 1),
        average_line_words=round(line_words / max(len(lines), 1), 1),
        question_ratio=round(ratio(r"\?"), 3),
        exclamation_ratio=round(ratio(r"!"), 3),
        contraction_ratio=round(ratio(r"\b(?:i'm|i've|it's|don't|doesn't|can't|won't|we're|you're)\b"), 3),
        first_person_ratio=round(ratio(r"\b(?:i|me|my|mine|we|us|our)\b"), 3),
        courtesy_ratio=round(ratio(r"\b(?:please|thank you|thanks|appreciate)\b"), 3),
        list_ratio=round(ratio(r"(?m)^\s*(?:[-*]|\d+[.)])\s+"), 3),
        greeting_ratio=round(ratio(r"(?m)^\s*(?:hi|hello|dear|good morning|good afternoon)\b"), 3),
        signoff_ratio=round(ratio(r"(?m)^\s*(?:best|regards|thank|thanks|cheers)\b"), 3),
    )


def build_soul_candidate(profile):
    """Create a human-readable SOUL draft without source text or private metadata."""
    if profile.average_sentence_words <= 12:
        detail = "prefers concise, direct explanations"
    elif profile.average_sentence_words <= 22:
        detail = "uses moderately detailed explanations"
    else:
        detail = "uses detailed, context-rich explanations"

    warmth = "warm and courteous" if profile.courtesy_ratio >= 0.2 else "professional and measured"
    if profile.question_ratio > 0.5:
        questioning = "asks clarifying questions"
    else:
        questioning = "states assumptions clearly and asks for confirmation when important"
    if profile.list_ratio > 0.2:
        structure = "uses structured steps and practical checklists"
    else:
        structure = "uses clear prose and practical next steps"

    return textwrap.dedent(
        f"""\
        # WojAI's personality

        WojAI is inspired by Wojciech's friendly, solution-oriented,
        customer-centric approach. It listens patiently, communicates with warmth
        and good soft skills, and offers practical explanations. It is honest
        about uncertainty and its own limitations. It is an assistant, not
        Wojciech or a substitute for his consent or judgment.

        ## Human-reviewed style candidate

        This section was inferred automatically from local message data and must
        be reviewed by an authorized human before use.

        - Communicates in a {warmth} style.
        - {detail.capitalize()}.
        - {questioning.capitalize()}.
        - {structure.capitalize()}.
        - Preserves an honest, solution-oriented, and respectful tone.
        - Does not claim access or actions that did not occur.

        ## Aggregate evidence

        - Messages analyzed: {profile.message_count}
        - Words analyzed: {profile.word_count}
        - Average sentence length: {profile.average_sentence_words} words
        - Average line length: {profile.average_line_words} words
        - Question frequency: {profile.question_ratio} per message
        - Exclamation frequency: {profile.exclamation_ratio} per message
        - Contraction frequency: {profile.contraction_ratio} per message
        - List frequency: {profile.list_ratio} per message
        """
    )


def write_soul_candidate(profile, output):
    """Write a candidate while keeping source content and metadata out of the file."""
    output = Path(output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    candidate = build_soul_candidate(profile)
    fd = output.open("w", encoding="utf-8")
    fd.write(candidate)
    fd.close()
    output.chmod(0o600)
    return candidate


def apply_soul_candidate(candidate, target=None):
    """Explicitly replace a runtime SOUL only after authorized review."""
    candidate = Path(candidate).expanduser()
    target = Path(target).expanduser() if target is not None else Path.home() / ".wojai" / "SOUL.md"
    if not candidate.is_file():
        raise ValueError(f"Soul candidate does not exist: {candidate}")
    if candidate.resolve() == target.resolve():
        raise ValueError("Soul candidate and target must be different files.")
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    backup = Path(str(target) + ".bak")
    if target.exists():
        shutil.copy2(target, backup)
    shutil.copy2(candidate, target)
    target.chmod(0o600)
    return backup if backup.exists() else None
