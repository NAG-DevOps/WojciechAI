"""Content-free Forensic Lucid observation formatting."""

from datetime import datetime, timezone


def format_observation(event, model):
    """Format an observation without conversation content or credentials."""
    timestamp = datetime.now(timezone.utc).isoformat()
    safe_model = model.replace(" ", "_").replace("\n", "_")
    safe_event = "response" if event == "response" else "error"
    return (
        f"obs(timestamp={timestamp}; event={safe_event}; "
        f"model={safe_model}; content=redacted)"
    )
