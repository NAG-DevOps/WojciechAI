"""Read-only local RAG collection loading.

Collections are loaded only when explicitly requested.  Sources are local files
or directories; network and private-GitHub access are deliberately unsupported.
"""

from pathlib import Path


MAX_COLLECTION_BYTES = 2 * 1024 * 1024
MAX_FILES = 20
TEXT_SUFFIXES = {".txt", ".md", ".json", ".jsonl", ".csv", ".log", ".yaml", ".yml"}


def resolve_collections(config, names):
    """Resolve requested names and return the matching collection settings."""
    if not names:
        return []
    available = {
        collection["name"]: collection
        for collection in config.get("rag", {}).get("collections", [])
    }
    resolved = []
    for name in names:
        if name not in available:
            raise ValueError(
                f"Unknown RAG collection {name!r}. Available collections: "
                + (", ".join(sorted(available)) or "(none)")
            )
        collection = available[name]
        if collection.get("enabled", False) is not True:
            raise ValueError(f"RAG collection {name!r} is disabled.")
        resolved.append(collection)
    return resolved


def load_local_collection(collection):
    """Load a bounded amount of text from an explicitly configured local source."""
    source = Path(collection["source"]).expanduser()
    if not source.exists():
        raise ValueError(f"RAG source does not exist: {source}")

    if source.is_file():
        files = [source]
    elif source.is_dir():
        files = sorted(
            path
            for path in source.rglob("*")
            if not path.is_symlink() and path.is_file() and path.suffix.lower() in TEXT_SUFFIXES
        )[:MAX_FILES]
    else:
        raise ValueError(f"RAG source is not a local file or directory: {source}")

    chunks = []
    remaining = MAX_COLLECTION_BYTES
    for path in files:
        try:
            with path.open("rb") as stream:
                data = stream.read(remaining)
        except OSError as exc:
            raise ValueError(f"Could not read RAG source {path}: {exc.strerror}") from exc
        if not data:
            continue
        text = data.decode("utf-8", errors="replace")
        chunks.append(f"### Local source: {path}\n{text}")
        remaining -= len(data)
        if remaining <= 0:
            break

    if not chunks:
        raise ValueError(f"RAG collection {collection['name']!r} contains no readable text.")
    return "\n\n".join(chunks)
