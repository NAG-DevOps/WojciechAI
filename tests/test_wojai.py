import argparse
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import HumanMessage

from wojai.agent import build_graph
from wojai.cli import DEFAULT_URL, main, make_model, record_observation, validate_url


class WojAITests(unittest.TestCase):
    def test_graph_responds_and_preserves_history(self):
        graph = build_graph(FakeListChatModel(responses=["Hello", "Goodbye"]))
        first = graph.invoke({"messages": [HumanMessage(content="Hi")]})
        second = graph.invoke({"messages": [*first["messages"], HumanMessage(content="Bye")]})
        self.assertEqual([message.content for message in second["messages"]], ["Hi", "Hello", "Bye", "Goodbye"])

    def test_url_security(self):
        self.assertEqual(validate_url("http://127.0.0.1:11434/v1/"), "http://127.0.0.1:11434/v1")
        for url in ("http://example.com/v1", "https://user@example.com", "https://example.com/?key=secret"):
            with self.subTest(url=url), self.assertRaises(argparse.ArgumentTypeError):
                validate_url(url)

    def test_tokens_are_scoped_to_the_selected_endpoint(self):
        with patch.dict(os.environ, {"HF_TOKEN": "hf-test", "WOJAI_API_KEY": "other-test"}, clear=True):
            with patch("wojai.cli.ChatOpenAI") as factory:
                make_model("model", DEFAULT_URL)
                self.assertEqual(factory.call_args.kwargs["api_key"], "hf-test")
                make_model("model", "http://localhost:11434/v1")
                self.assertEqual(factory.call_args.kwargs["api_key"], "other-test")

    def test_missing_hugging_face_token(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(ValueError):
            make_model("model", DEFAULT_URL)

    def test_observation_contains_no_conversation_content(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "logs" / "observations.jsonl"
            record_observation(path, "response", "model")
            observation = json.loads(path.read_text())
            self.assertEqual(set(observation), {"timestamp", "event", "model"})
            self.assertEqual(observation["event"], "response")
            if os.name == "posix":
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_interactive_model_switch_and_history(self):
        models = [FakeListChatModel(responses=["First"]), FakeListChatModel(responses=["Second"])]
        output, errors = StringIO(), StringIO()
        with (
            patch("wojai.cli.make_model", side_effect=models) as factory,
            patch("sys.stdin.isatty", return_value=True),
            patch("builtins.input", side_effect=["Hi", "/model", "/model next", "Again", "/quit"]),
            redirect_stdout(output),
            redirect_stderr(errors),
        ):
            self.assertEqual(main(["--no-log"]), 0)
        self.assertIn("First", output.getvalue())
        self.assertIn("Second", output.getvalue())
        self.assertIn("Specify a model name", errors.getvalue())
        self.assertEqual(factory.call_args.args[0], "next")

    def test_piped_input(self):
        output = StringIO()
        with (
            patch("wojai.cli.make_model", return_value=FakeListChatModel(responses=["Answer"])),
            patch("sys.stdin", StringIO("Question")),
            redirect_stdout(output),
        ):
            self.assertEqual(main(["--no-log"]), 0)
        self.assertEqual(output.getvalue(), "Answer\n")


if __name__ == "__main__":
    unittest.main()
