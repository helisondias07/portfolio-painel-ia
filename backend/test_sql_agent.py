"""Read-only SQL boundary and retry behavior, using the synthetic SQLite seed."""
import sqlite3
import unittest
from unittest.mock import patch

from .server import _execute_readonly, ask, ask_llm, connect


class SQLSafetyTests(unittest.TestCase):
    def test_rejects_write_statements(self):
        with self.assertRaises(ValueError):
            _execute_readonly("DROP TABLE orders")

    def test_rejects_unapproved_tables(self):
        with self.assertRaises(sqlite3.DatabaseError):
            _execute_readonly("SELECT * FROM sqlite_master")

    def test_rejects_multiple_statements(self):
        with self.assertRaises(ValueError):
            _execute_readonly("SELECT 1; DROP TABLE orders")

    def test_retries_once_after_invalid_model_sql(self):
        with patch("backend.server._model_sql", side_effect=[("DROP TABLE orders", []), ("SELECT COUNT(*) FROM orders", [])]):
            result = ask_llm("Quantos pedidos há?")
        self.assertEqual(result["attempts"], 2)
        self.assertEqual(result["value"]["COUNT(*)"], 2000)
        with connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM orders").fetchone()[0], 2000)

    def test_baseline_mode_does_not_call_ollama(self):
        result = ask("Quanto vendi de ghee em novembro?", mode="baseline")
        self.assertEqual(result["engine"], "baseline")
        self.assertEqual(result["value"]["value"], 104286)


if __name__ == "__main__":
    unittest.main()
