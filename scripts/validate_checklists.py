"""Validate English review checklists against the repository's JSON schema."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from jsonschema import Draft7Validator
from jsonschema.exceptions import SchemaError


SCHEMA_PATH = Path("checklists/checklist.schema.json")


def checklist_paths(root, base=None):
    """Select all source checklists, or those added/modified by a PR."""
    directory = root / "checklists"
    if base is None:
        return sorted(directory.glob("*.en.json"))

    result = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", "--diff-filter=AMT",
         "-z", base, "HEAD", "--", "checklists/"],
        cwd=root,
        check=True,
        stdout=subprocess.PIPE,
    )
    changed = [Path(name.decode("utf-8")) for name in result.stdout.split(b"\0") if name]
    if SCHEMA_PATH in changed:
        # Schema changes can affect even checklists that were not modified.
        return sorted(directory.glob("*.en.json"))
    return sorted(
        root / path for path in changed
        if path.parent == Path("checklists") and path.name.endswith(".en.json")
    )


def read_json(path):
    # Spreadsheet exports may include a UTF-8 byte order mark.
    return json.loads(path.read_text(encoding="utf-8-sig"))


def validate(root, base=None):
    """Return false and report the file and JSON path for validation errors."""
    schema_path = root / SCHEMA_PATH
    try:
        schema = read_json(schema_path)
        Draft7Validator.check_schema(schema)
        validator = Draft7Validator(schema)
    except (OSError, UnicodeError, ValueError, SchemaError) as error:
        print(f"{SCHEMA_PATH}: {error}", file=sys.stderr)
        return False

    paths = checklist_paths(root, base)
    valid = True
    for path in paths:
        relative_path = path.relative_to(root)
        try:
            checklist = read_json(path)
        except (OSError, UnicodeError, ValueError) as error:
            print(f"{relative_path}: {error}", file=sys.stderr)
            valid = False
            continue
        for error in validator.iter_errors(checklist):
            print(f"{relative_path}: {error.json_path}: {error.message}", file=sys.stderr)
            valid = False

    if valid:
        print(f"Validated {len(paths)} English checklist(s).")
    return valid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="Validate checklists changed since this Git ref")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    return 0 if validate(root, args.base) else 1


if __name__ == "__main__":
    sys.exit(main())
