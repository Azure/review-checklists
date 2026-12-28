import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate_checklists import checklist_paths, validate


class ChecklistValidationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        (self.root / "checklists").mkdir()
        self.schema = {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "type": "object",
            "required": ["items"],
            "properties": {
                "items": {
                    "type": "array",
                    "items": {"type": "object", "required": ["guid"]},
                }
            },
        }
        self.write("checklist.schema.json", self.schema)
        self.write("example_checklist.en.json", {"items": [{"guid": "sample"}]})
        self.git("init", "-q")
        self.git("add", ".")
        self.commit("baseline")
        self.base = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.root), *args], text=True
        )

    def commit(self, message):
        self.git("add", "-A")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", message)

    def write(self, name, data):
        (self.root / "checklists" / name).write_text(json.dumps(data), encoding="utf-8")

    def run_validation(self, base=None):
        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            result = validate(self.root, base)
        return result, stderr.getvalue()

    def test_valid_checklist(self):
        self.assertEqual(self.run_validation(), (True, ""))

    def test_missing_required_field(self):
        self.write("example_checklist.en.json", {"items": [{}]})
        valid, errors = self.run_validation()
        self.assertFalse(valid)
        self.assertIn("checklists/example_checklist.en.json: $.items[0]", errors)
        self.assertIn("guid", errors)

    def test_malformed_json(self):
        path = self.root / "checklists" / "example_checklist.en.json"
        path.write_text("{", encoding="utf-8")
        valid, errors = self.run_validation()
        self.assertFalse(valid)
        self.assertIn("checklists/example_checklist.en.json:", errors)

    def test_changed_sources_only(self):
        self.write("new_checklist.en.json", {"items": []})
        self.write("example_checklist.es.json", {})
        self.commit("add checklist and translation")
        self.assertEqual(
            [path.name for path in checklist_paths(self.root, self.base)],
            ["new_checklist.en.json"],
        )
        self.assertEqual(self.run_validation(self.base), (True, ""))

    def test_changed_invalid_checklist_fails(self):
        self.write("example_checklist.en.json", {"items": [{}]})
        self.commit("remove required field")
        valid, errors = self.run_validation(self.base)
        self.assertFalse(valid)
        self.assertIn("guid", errors)

    def test_no_checklist_changes(self):
        self.assertEqual(checklist_paths(self.root, self.base), [])
        self.assertEqual(self.run_validation(self.base), (True, ""))

    def test_deleted_checklist_is_not_validated(self):
        (self.root / "checklists" / "example_checklist.en.json").unlink()
        self.commit("remove checklist")
        self.assertEqual(checklist_paths(self.root, self.base), [])

    def test_schema_change_checks_unchanged_checklists(self):
        self.schema["required"].append("metadata")
        self.write("checklist.schema.json", self.schema)
        self.commit("change schema")
        valid, errors = self.run_validation(self.base)
        self.assertFalse(valid)
        self.assertIn("metadata", errors)

    def test_invalid_schema(self):
        self.write("checklist.schema.json", {"type": "not-a-type"})
        valid, errors = self.run_validation()
        self.assertFalse(valid)
        self.assertIn("checklists/checklist.schema.json:", errors)


if __name__ == "__main__":
    unittest.main()
