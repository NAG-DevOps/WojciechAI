"""The conversational graph and its operating instructions."""

from importlib.resources import files
from pathlib import Path

from langchain_core.messages import SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph

# Keep the packaged defaults as core instructions even when users customize prompts.
PERSONALITY = files("wojai").joinpath("prompts", "SOUL.md").read_text(encoding="utf-8")
GUARDRAILS = files("wojai").joinpath("prompts", "GUARDRAILS.md").read_text(encoding="utf-8")
VERBOSITY = {
    "brief": "Answer concisely.",
    "info": "Give a helpful, detailed answer with relevant context.",
    "debug": "Give a thorough explanation and practical diagnostic steps.",
}


def _runtime_prompt(name, path=None):
    """Load an explicit or user-local prompt, falling back to the packaged file."""
    if path is not None:
        source = Path(path).expanduser()
    else:
        user_file = Path.home() / ".wojai" / name
        source = user_file if user_file.exists() else files("wojai").joinpath("prompts", name)
    try:
        return source.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"Could not read runtime {name}: {source}") from exc


def build_graph(model, verbosity="info", *, soul_path=None, guardrails_path=None):
    """Build a graph using a LangChain chat model."""
    soul = _runtime_prompt("SOUL.md", soul_path)
    guardrails = _runtime_prompt("GUARDRAILS.md", guardrails_path)
    additional_soul = f"\nRuntime personality:\n{soul}" if soul != PERSONALITY else ""
    additional_guardrails = (
        f"\nAdditional runtime guardrails:\n{guardrails}" if guardrails != GUARDRAILS else ""
    )
    instruction = SystemMessage(
        content=(
            f"{PERSONALITY}\n{GUARDRAILS}\n"
            f"{additional_soul}{additional_guardrails}\n{VERBOSITY[verbosity]}"
        )
    )

    def respond(state: MessagesState):
        return {"messages": [model.invoke([instruction, *state["messages"]])]}

    graph = StateGraph(MessagesState)
    graph.add_node("respond", respond)
    graph.add_edge(START, "respond")
    graph.add_edge("respond", END)
    return graph.compile()
