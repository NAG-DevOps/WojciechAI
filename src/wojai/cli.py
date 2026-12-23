"""Command-line entry point."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

from wojai.agent import VERBOSITY, build_graph

DEFAULT_URL = "https://router.huggingface.co/v1"
DEFAULT_MODEL = "Qwen/Qwen2.5-7B-Instruct"


def validate_url(value):
    try:
        url = urlsplit(value)
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.username is not None
            or url.password is not None
            or url.query
            or url.fragment
        ):
            raise ValueError
        url.port
        if url.scheme == "http" and url.hostname not in ("localhost", "127.0.0.1", "::1"):
            raise ValueError
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "Use an HTTPS URL without credentials, query, or fragment; HTTP is allowed only on loopback."
        ) from exc
    return value.rstrip("/")


def record_observation(path, event, model):
    """Append a content-free observation; this is not Forensic Lucid syntax."""
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    observation = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "model": model,
    }
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as stream:
        stream.write(json.dumps(observation, ensure_ascii=True) + "\n")


def make_model(name, base_url):
    if base_url == DEFAULT_URL:
        key = os.environ.get("HF_TOKEN")
        if not key:
            raise ValueError("Set HF_TOKEN to use the Hugging Face inference router.")
    else:
        key = os.environ.get("WOJAI_API_KEY", "not-required")
    return ChatOpenAI(model=name, base_url=base_url, api_key=key)


def main(argv=None):
    parser = argparse.ArgumentParser(description="WojAI: a friendly sysadmin assistant")
    parser.add_argument("--model", default=os.environ.get("WOJAI_MODEL", DEFAULT_MODEL))
    parser.add_argument("--base-url", type=validate_url, default=os.environ.get("WOJAI_BASE_URL", DEFAULT_URL))
    parser.add_argument("--verbosity", choices=VERBOSITY, default="info")
    parser.add_argument("--message", help="Send one message and exit")
    parser.add_argument("--log", type=Path, default=Path.home() / ".wojai" / "observations.jsonl")
    parser.add_argument("--no-log", action="store_true", help="Disable observation logging")
    args = parser.parse_args(argv)
    log_path = None if args.no_log else args.log
    name = args.model
    try:
        graph = build_graph(make_model(name, args.base_url), args.verbosity)
    except ValueError as exc:
        parser.error(str(exc))

    messages = []

    def ask(text):
        nonlocal messages
        try:
            result = graph.invoke({"messages": [*messages, HumanMessage(content=text)]})
            messages = result["messages"]
            print(messages[-1].text)
        except Exception:
            print("Request failed. Check your model, endpoint, credentials, and network.", file=sys.stderr)
            try:
                record_observation(log_path, "error", name)
            except OSError:
                print("Could not write observation log.", file=sys.stderr)
            return False
        try:
            record_observation(log_path, "response", name)
        except OSError:
            print("Could not write observation log.", file=sys.stderr)
        return True

    if args.message is not None:
        return 0 if ask(args.message) else 1
    if not sys.stdin.isatty():
        return 0 if ask(sys.stdin.read()) else 1
    print("WojAI: enter a question, /model NAME to switch models, or /quit to exit.")
    while True:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if text in ("/quit", "/exit"):
            return 0
        if text == "/model" or text.startswith("/model "):
            new_name = text.removeprefix("/model").strip()
            if new_name:
                graph = build_graph(make_model(new_name, args.base_url), args.verbosity)
                name = new_name
            else:
                print("Specify a model name.", file=sys.stderr)
            continue
        if text:
            ask(text)


if __name__ == "__main__":
    sys.exit(main())
