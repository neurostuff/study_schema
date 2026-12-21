"""Validate the example documents against the LinkML schemas and the generated JSON Schemas.

Every valid example must pass both validators, and every file under an `invalid/` directory
listed here must fail both:

    python tools/validate_examples.py

The LinkML side calls `linkml.validator.validate`, the library `linkml-validate` runs. The
command itself is not used because its JSON loader drops empty lists before validating, so
a record stating `"devices": []` -- which the schema requires -- would be reported as
missing the list. That loader also drops nulls, which this does too before the LinkML pass:
the models write an unset field as `null`, and LinkML's own rendering of a rule's
`value_presence: ABSENT` counts a `null` as present. The published JSON Schema is
post-processed to read `null` as absent, so its pass gets the file as written.

The license and identifier examples are fragments of a parsed paper; tests/test_licensing.py
and tests/test_identifiers.py validate them inside one.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

import jsonschema as jsonschema_validator
from linkml.validator import validate

from study_schema import jsonschema, linkml

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
STUDY = "x7Ex4mpleA01"


@dataclass(frozen=True)
class Examples:
    schema: Path
    target: str
    document: str
    valid: tuple[Path, ...]
    invalid: tuple[Path, ...] = ()


SETS = (
    Examples(
        linkml.RECORD,
        "Study",
        "study-record",
        valid=(EXAMPLES / "run" / "records" / f"{STUDY}.extraction.json",),
        invalid=tuple(sorted((EXAMPLES / "records" / "invalid").glob("*.json"))),
    ),
    Examples(
        linkml.PAPER_PARSE,
        "ParsedPaper",
        "parsed-paper",
        valid=(EXAMPLES / "corpus" / STUDY / "parse" / "parsed_paper.json",),
    ),
    Examples(
        linkml.PAPER_PARSE,
        "CoordinateParse",
        "coordinate-parse",
        valid=(
            EXAMPLES / "corpus" / STUDY / "parse" / "coordinate_parse.json",
            EXAMPLES / "run" / "revisions" / f"{STUDY}.coordinate_parse.json",
        ),
    ),
)


def _without_nulls(node):
    """`node` with every null-valued key removed, at every depth."""
    if isinstance(node, dict):
        return {key: _without_nulls(value) for key, value in node.items() if value is not None}
    if isinstance(node, list):
        return [_without_nulls(item) for item in node]
    return node


def _errors(examples: Examples, path: Path) -> tuple[list[str], list[str]]:
    """(LinkML messages, JSON Schema messages) for one file."""
    instance = json.loads(path.read_text("utf-8"))
    report = validate(_without_nulls(instance), str(examples.schema), examples.target)
    linkml_errors = [result.message for result in report.results]
    document = jsonschema.load(examples.document)
    checker = jsonschema_validator.Draft202012Validator(document)
    json_errors = [error.message for error in checker.iter_errors(instance)]
    return linkml_errors, json_errors


def main() -> int:
    failures = []
    for examples in SETS:
        for path in examples.valid:
            linkml_errors, json_errors = _errors(examples, path)
            for validator, errors in (("linkml", linkml_errors), ("jsonschema", json_errors)):
                for message in errors:
                    failures.append(f"{path.relative_to(ROOT)}: {validator}: {message}")
            print(f"valid    {path.relative_to(ROOT)}")
        for path in examples.invalid:
            linkml_errors, json_errors = _errors(examples, path)
            for validator, errors in (("linkml", linkml_errors), ("jsonschema", json_errors)):
                if not errors:
                    failures.append(f"{path.relative_to(ROOT)}: {validator} accepted an invalid example")
            print(f"invalid  {path.relative_to(ROOT)}  ({len(linkml_errors)} linkml, {len(json_errors)} jsonschema)")
    for failure in failures:
        print(failure, file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
