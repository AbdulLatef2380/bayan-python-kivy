import ast
import json
import os
import tempfile
import unittest
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / "main.py"
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))
FUNCTIONS = {
    node.name: node for node in TREE.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
}


def load_functions(*names, **globals_):
    module = ast.Module(body=[FUNCTIONS[name] for name in names], type_ignores=[])
    namespace = {"json": json, "os": os, "tempfile": tempfile, **globals_}
    exec(compile(module, str(SOURCE), "exec"), namespace)
    return namespace


class AtomicPersistenceTests(unittest.TestCase):
    def test_atomic_json_write_replaces_valid_file(self):
        ns = load_functions("_atomic_json_write")
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "state.json")
            ns["_atomic_json_write"](path, {"ok": True})
            self.assertEqual(json.loads(Path(path).read_text()), {"ok": True})
            self.assertEqual(os.listdir(folder), ["state.json"])

    def test_formula_leading_text_is_neutralized(self):
        safe = load_functions("_spreadsheet_safe")["_spreadsheet_safe"]
        for value in ("=1+1", " +SUM(A1:A2)", "-3+4", "@cmd"):
            self.assertTrue(safe(value).startswith("'"))
        self.assertEqual(safe(3.5), 3.5)
        self.assertEqual(safe("ordinary text"), "ordinary text")

    def test_backup_validation_requires_core_lists_and_types(self):
        validate = load_functions("_validated_backup")["_validated_backup"]
        self.assertEqual(validate({"books": {"accounts": [], "entries": []}})["books"]["entries"], [])
        for bad in (
            None,
            {"books": {"accounts": {}, "entries": []}},
            {"books": {"accounts": [], "entries": [], "debts": {}}},
            {"books": {"accounts": [], "entries": [], "fx_rates": []}},
        ):
            with self.assertRaises(ValueError):
                validate(bad)

    def test_json_import_restores_all_supported_book_fields(self):
        books = {}
        state = {"cur": "EUR", "tax_rate": 0}
        import_backup = load_functions(
            "_validated_backup", "import_backup_json", BOOKS=books,
            STATE=state, CURRENCIES={"USD", "EUR"},
        )["import_backup_json"]
        payload = {
            "accounts": [], "entries": [{"id": 1}], "debts": [{"id": 2}],
            "fx_rates": {"USD": 1.2}, "invoices": [{"id": 3}],
            "bank_notices": [{"id": 4}], "receipts": [{"id": 5}],
            "bn_seq": 6,
        }
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "backup.json")
            Path(path).write_text(json.dumps({"books": payload, "cur": "USD", "tax_rate": 7.5}), encoding="utf-8")
            self.assertEqual(import_backup(path), 1)
        for key in ("accounts", "entries", "debts", "fx_rates", "invoices", "bank_notices", "receipts", "bn_seq"):
            self.assertEqual(books[key], payload[key])
        self.assertEqual(state["cur"], "USD")
        self.assertEqual(state["tax_rate"], 7.5)


class JournalImportTests(unittest.TestCase):
    def test_invalid_later_group_does_not_import_earlier_group(self):
        books = {"entries": [{"id": 1}], "seq": 2}

        def parse(value, default):
            return float(value) if value else default

        def validate_entry(date, desc, lines):
            if date == "bad":
                raise ValueError("invalid date")
            return {"id": -1, "date": date, "desc": desc, "lines": lines}

        importer = load_functions(
            "import_journal_rows", BOOKS=books, parse=parse, validate_entry=validate_entry
        )["import_journal_rows"]
        rows = [
            ["2026-01-01", "good", "100", "10", "0"],
            ["2026-01-01", "good", "200", "0", "10"],
            ["bad", "bad", "100", "10", "0"],
            ["bad", "bad", "200", "0", "10"],
        ]
        with self.assertRaises(ValueError):
            importer(rows)
        self.assertEqual(books, {"entries": [{"id": 1}], "seq": 2})

    def test_valid_journal_import_assigns_sequential_ids(self):
        books = {"entries": [], "seq": 7}

        def parse(value, default):
            return float(value) if value else default

        def validate_entry(date, desc, lines):
            return {"id": 0, "date": date, "desc": desc, "lines": lines}

        importer = load_functions(
            "import_journal_rows", BOOKS=books, parse=parse, validate_entry=validate_entry
        )["import_journal_rows"]
        rows = [
            ["2026-01-01", "one", "100", "10", "0"],
            ["2026-01-01", "one", "200", "0", "10"],
        ]
        self.assertEqual(importer(rows), 1)
        self.assertEqual(books["entries"][0]["id"], 7)
        self.assertEqual(books["seq"], 8)


if __name__ == "__main__":
    unittest.main()
