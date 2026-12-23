"""Safe configuration loading for WojAI providers and optional capabilities."""

from copy import deepcopy
from dataclasses import dataclass
import json
import os
from pathlib import Path
from urllib.parse import urlsplit


DEFAULT_CONFIG = {
    "providers": {
        "huggingface": {
            "base_url": "https://router.huggingface.co/v1",
            "default_model": "Qwen/Qwen2.5-7B-Instruct",
            "api_key_env": "HF_TOKEN",
        },
        "ollama": {
            "base_url": "http://127.0.0.1:11434/v1",
            "default_model": "qwen2.5:7b",
            "api_key_env": None,
        },
    },
    "mcp": {"servers": []},
    "rag": {"collections": []},
    "databases": {},
    "frontier": {"enabled": False, "providers": []},
}


@dataclass(frozen=True)
class Provider:
    """One OpenAI-compatible model provider."""

    name: str
    base_url: str
    default_model: str
    api_key_env: str | None = None


def _validate_url(value):
    """Restrict remote endpoints to HTTPS and HTTP to loopback only."""
    if not isinstance(value, str):
        raise ValueError("base_url must be a string")
    url = urlsplit(value)
    if (
        url.scheme not in ("http", "https")
        or not url.hostname
        or url.username is not None
        or url.password is not None
        or url.query
        or url.fragment
    ):
        raise ValueError(
            "Use an HTTPS URL without credentials, query, or fragment; "
            "HTTP is allowed only on loopback."
        )
    url.port
    if url.scheme == "http" and url.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("HTTP endpoints must use localhost or a loopback address.")
    return value.rstrip("/")


def deep_merge(base, override):
    """Merge a user configuration without mutating its nested defaults."""
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = deepcopy(value)
    return merged


def load_config(path=None):
    """Load a JSON config, returning safe defaults if no file is selected."""
    if path is None:
        path = Path.home() / ".wojai" / "config.json"
    path = Path(path)
    if not path.exists():
        return deepcopy(DEFAULT_CONFIG)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise ValueError("Configuration root must be a JSON object.")
    return validate_config(deep_merge(DEFAULT_CONFIG, data))


def validate_config(config):
    """Validate provider and optional capability configuration boundaries."""
    if not isinstance(config, dict):
        raise ValueError("Configuration root must be a JSON object.")

    providers = config.get("providers")
    if not isinstance(providers, dict):
        raise ValueError("providers must be a JSON object.")
    for name, settings in providers.items():
        if not isinstance(name, str) or not name:
            raise ValueError("Provider names must be non-empty strings.")
        if not isinstance(settings, dict):
            raise ValueError(f"Provider {name!r} must be a JSON object.")
        _validate_url(settings.get("base_url"))
        if not isinstance(settings.get("default_model"), str) or not settings["default_model"]:
            raise ValueError(f"Provider {name!r} requires default_model.")
        api_key_env = settings.get("api_key_env")
        if api_key_env is not None and (
            not isinstance(api_key_env, str)
            or not api_key_env
            or not api_key_env.isidentifier()
        ):
            raise ValueError(f"Provider {name!r} has an invalid api_key_env.")

    mcp = config.get("mcp", {})
    if not isinstance(mcp, dict):
        raise ValueError("mcp must be a JSON object.")
    servers = mcp.get("servers", [])
    if not isinstance(servers, list):
        raise ValueError("mcp.servers must be an array.")
    for server in servers:
        if not isinstance(server, dict):
            raise ValueError("Each MCP server must be a JSON object.")
        if not isinstance(server.get("name"), str) or not server["name"]:
            raise ValueError("Each MCP server requires a name.")
        if server.get("transport", "stdio") not in ("stdio",):
            raise ValueError("Only explicitly reviewed stdio MCP transports are supported.")
        command = server.get("command")
        args = server.get("args", [])
        env = server.get("env", {})
        if not isinstance(command, str) or not command:
            raise ValueError(f"MCP server {server['name']!r} requires command.")
        if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
            raise ValueError(f"MCP server {server['name']!r} args must be strings.")
        if not isinstance(env, dict) or not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in env.items()
        ):
            raise ValueError(f"MCP server {server['name']!r} env must map strings.")
        if server.get("enabled", False) and command.split("/")[-1].startswith("."):
            raise ValueError("MCP commands must be named executables, not relative scripts.")

    rag = config.get("rag", {})
    if not isinstance(rag, dict):
        raise ValueError("rag must be a JSON object.")
    collections = rag.get("collections", [])
    if not isinstance(collections, list):
        raise ValueError("rag.collections must be an array.")
    for collection in collections:
        if not isinstance(collection, dict):
            raise ValueError("Each RAG collection must be a JSON object.")
        if not isinstance(collection.get("name"), str) or not collection["name"]:
            raise ValueError("Each RAG collection requires a name.")
        if collection.get("visibility") not in (None, "public", "private"):
            raise ValueError("RAG visibility must be public or private.")
        if collection.get("enabled", False) and not collection.get("source"):
            raise ValueError(f"RAG collection {collection['name']!r} requires source.")

    databases = config.get("databases", {})
    if not isinstance(databases, dict):
        raise ValueError("databases must be a JSON object.")
    for name, database in databases.items():
        if not isinstance(name, str) or not name or not isinstance(database, dict):
            raise ValueError("Database profiles must be named JSON objects.")
        if set(database) - {"driver", "host", "port", "database", "user", "password_env", "enabled", "tls"}:
            raise ValueError(f"Database {name!r} has unknown settings.")
        if database.get("driver") not in ("postgresql", "mysql"):
            raise ValueError(f"Database {name!r} requires driver postgresql or mysql.")
        for field in ("host", "database", "user", "password_env"):
            value = database.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Database {name!r} requires {field}.")
        if not database["password_env"].isidentifier():
            raise ValueError(f"Database {name!r} has an invalid password_env.")
        port = database.get("port", 5432 if database["driver"] == "postgresql" else 3306)
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError(f"Database {name!r} has an invalid port.")
        for field in ("enabled", "tls"):
            if field in database and not isinstance(database[field], bool):
                raise ValueError(f"Database {name!r} {field} must be a boolean.")
        if not database.get("tls", True) and database["host"] not in ("localhost", "127.0.0.1", "::1"):
            raise ValueError("Database TLS can only be disabled on loopback.")

    frontier = config.get("frontier", {})
    if not isinstance(frontier, dict):
        raise ValueError("frontier must be a JSON object.")
    if not isinstance(frontier.get("enabled", False), bool):
        raise ValueError("frontier.enabled must be a boolean.")
    if not isinstance(frontier.get("providers", []), list):
        raise ValueError("frontier.providers must be an array.")
    return config


def get_providers(config):
    """Return validated providers in configuration name order."""
    providers = []
    for name, settings in config["providers"].items():
        providers.append(
            Provider(
                name=name,
                base_url=_validate_url(settings["base_url"]),
                default_model=settings["default_model"],
                api_key_env=settings.get("api_key_env"),
            )
        )
    return providers


def get_provider(config, name=None):
    """Resolve a named provider or raise a user-facing configuration error."""
    providers = {provider.name: provider for provider in get_providers(config)}
    if name is None:
        name = "huggingface" if "huggingface" in providers else next(iter(providers))
    try:
        return providers[name]
    except KeyError as exc:
        raise ValueError(
            f"Unknown provider {name!r}. Available providers: "
            + ", ".join(sorted(providers))
        ) from exc
