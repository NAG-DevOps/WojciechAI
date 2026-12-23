from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import ssl
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from wojai.cli import main
from wojai.config import load_config, validate_config
from wojai.database import execute_query


def profile(driver="postgresql"):
    return {
        "driver": driver, "host": "localhost", "database": "inventory",
        "user": "reader", "password_env": "TEST_DB_PASSWORD", "enabled": True,
    }


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config()
        self.config["databases"] = {"inventory": profile()}

    def test_example_profiles_are_valid_and_disabled(self):
        path = Path(__file__).resolve().parents[1] / "examples/wojai-config.json"
        databases = load_config(path)["databases"]
        self.assertEqual(set(databases), {"example-postgres", "example-mysql"})
        self.assertTrue(all(not item["enabled"] for item in databases.values()))

    def test_validation_rejects_bad_profiles(self):
        for changes in (
            {"driver": "sqlite"}, {"port": True}, {"port": 0},
            {"enabled": "true"}, {"password_env": "NOT VALID"},
            {"password": "do-not-store"}, {"host": "remote.example", "tls": False},
        ):
            with self.subTest(changes=changes):
                self.config["databases"]["inventory"] = profile() | changes
                with self.assertRaises(ValueError):
                    validate_config(self.config)
        validate_config(self.config | {"databases": {"mysql": profile("mysql")}})

    def test_requires_enabled_profile_approval_and_password(self):
        connect = Mock()
        with patch.dict("sys.modules", {"psycopg": SimpleNamespace(connect=connect)}), \
                patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "approval"):
                execute_query(self.config, "inventory", "SELECT 1", [])
            with self.assertRaisesRegex(ValueError, "unknown or disabled"):
                execute_query(self.config, "missing", "SELECT 1", [], True)
            self.config["databases"]["inventory"]["enabled"] = False
            with self.assertRaisesRegex(ValueError, "unknown or disabled"):
                execute_query(self.config, "inventory", "SELECT 1", [], True)
            self.config["databases"]["inventory"]["enabled"] = True
            with self.assertRaisesRegex(ValueError, "environment variable"):
                execute_query(self.config, "inventory", "SELECT 1", [], True)
            connect.assert_not_called()

    def test_postgres_query_is_parameterized_and_results_bounded(self):
        cursor = Mock(description=[("value",)])
        cursor.fetchmany.return_value = [(i,) for i in range(101)]
        connection = Mock()
        connection.cursor.return_value = cursor
        connect = Mock(return_value=connection)
        with patch.dict(os.environ, {"TEST_DB_PASSWORD": "test-password"}), \
                patch.dict("sys.modules", {"psycopg": SimpleNamespace(connect=connect)}):
            result = execute_query(self.config, "inventory", "SELECT %s", [7], True)
        self.assertEqual(len(result["rows"]), 100)
        self.assertTrue(result["truncated"])
        self.assertEqual(result["columns"], ["value"])
        cursor.execute.assert_called_once_with("SELECT %s", (7,))
        self.assertEqual(connect.call_args.kwargs["sslmode"], "verify-full")
        connection.commit.assert_called_once()
        connection.close.assert_called_once()
        cursor.close.assert_called_once()

    def test_mysql_updates_and_tls_settings(self):
        self.config["databases"]["inventory"] = profile("mysql")
        cursor = Mock(description=None, rowcount=2)
        connection = Mock()
        connection.cursor.return_value = cursor
        connect = Mock(return_value=connection)
        driver = SimpleNamespace(connect=connect, cursors=SimpleNamespace(SSCursor=object()))
        with patch.dict(os.environ, {"TEST_DB_PASSWORD": "test-password"}), \
                patch.dict("sys.modules", {"pymysql": driver}):
            result = execute_query(self.config, "inventory", "UPDATE t SET v = %s", [1], True)
            self.assertIsInstance(connect.call_args.kwargs["ssl"], ssl.SSLContext)
            self.config["databases"]["inventory"]["tls"] = False
            execute_query(self.config, "inventory", "SELECT '100%'", [], True)
            self.assertTrue(connect.call_args.kwargs["ssl_disabled"])
            cursor.execute.assert_called_with("SELECT '100%'")
        self.assertEqual(result, {"rowcount": 2})
        self.assertEqual(connection.commit.call_count, 2)

    def test_failure_rolls_back_and_redacts_driver_error(self):
        cursor = Mock()
        cursor.execute.side_effect = RuntimeError("sensitive driver details")
        connection = Mock()
        connection.cursor.return_value = cursor
        with patch.dict(os.environ, {"TEST_DB_PASSWORD": "test-password"}), \
                patch.dict("sys.modules", {"psycopg": SimpleNamespace(connect=Mock(return_value=connection))}):
            with self.assertRaises(ValueError) as error:
                execute_query(self.config, "inventory", "SELECT 1", [], True)
        self.assertNotIn("sensitive", str(error.exception))
        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        cursor.close.assert_called_once()
        connection.close.assert_called_once()

    def test_cli_executes_only_explicitly_approved_database_request(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps(self.config), encoding="utf-8")
            output = StringIO()
            with patch("wojai.cli.execute_query", return_value={"rows": [[1]]}) as query, \
                    patch("wojai.cli.make_model_from_provider") as model, redirect_stdout(output):
                result = main(["--config", str(path), "--database", "inventory",
                               "--sql", "SELECT %s", "--sql-params", "[1]",
                               "--approve-database-query"])
            self.assertEqual(result, 0)
            self.assertEqual(json.loads(output.getvalue()), {"rows": [[1]]})
            query.assert_called_once_with(self.config, "inventory", "SELECT %s", [1], approved=True)
            model.assert_not_called()
            with patch("wojai.cli.execute_query") as query, redirect_stderr(StringIO()):
                for args in (
                    ["--database", "inventory", "--sql", "SELECT 1"],
                    ["--database", "inventory", "--sql", "SELECT 1", "--approve-database-query", "--message", "Hi"],
                    ["--database", "inventory", "--sql", "SELECT 1", "--approve-database-query", "--sql-params", "bad"],
                ):
                    with self.assertRaises(SystemExit):
                        main(["--config", str(path), *args])
                query.assert_not_called()


if __name__ == "__main__":
    unittest.main()
