"""Constraints LinkML loads without complaint but that would be wrong, checked through SchemaView.

linkml-lint checks the YAML's form; these check what it means: a rule naming a slot its
class does not have is silently never evaluated, and a vocabulary offering `unstated` asks
an extractor for a second encoding of missingness.
"""

from __future__ import annotations

import json

import pytest


def test_every_rule_names_slots_its_class_has(record_view):
    unknown = []
    for name, cls in record_view.all_classes().items():
        slots = set(record_view.class_slots(name))
        for rule in cls.rules or []:
            for block in (rule.preconditions, rule.postconditions):
                if block is None:
                    continue
                unknown += [f"{name}: {slot}" for slot in block.slot_conditions or {} if slot not in slots]
    assert unknown == []


def test_no_vocabulary_offers_unstated(record_view):
    """A fact the source does not report is `extraction_status: not_reported` in its
    evidence entry, the one encoding of missingness; these descriptions are the extraction
    prompt, so a vocabulary declaring `unstated` would ask for exactly what that rules out."""
    offering = [
        name
        for name, enum in record_view.all_enums().items()
        if "unstated" in (enum.permissible_values or {})
    ]
    assert offering == []


_RECORD_EXAMPLE = "examples/run/records/x7Ex4mpleA01.extraction.json"


@pytest.mark.parametrize(
    ("scope", "regions", "valid"),
    [
        ("whole_brain", None, True),
        ("whole_brain", [], True),
        ("whole_brain", ["r1"], False),
        ("roi", ["r1"], True),
        ("roi", None, False),
        ("roi", [], False),
    ],
)
def test_the_json_schema_reads_null_and_empty_as_absent(scope, regions, valid):
    """The models write an unset slot as `null`; a rule must not count that as a value."""
    import jsonschema as jsonschema_validator

    from conftest import ROOT
    from study_schema import jsonschema

    instance = json.loads((ROOT / _RECORD_EXAMPLE).read_text("utf-8"))
    instance["regions"] = [{"local_id": "r1", "name": "Ventral striatum", "definition_method": "atlas"}]
    analysis = instance["analyses"][0]
    analysis["spatial_scope"], analysis["regions"] = scope, regions
    checker = jsonschema_validator.Draft202012Validator(jsonschema.load("study-record"))
    errors = [e.message for e in checker.iter_errors(instance)]
    assert (errors == []) == valid, errors
