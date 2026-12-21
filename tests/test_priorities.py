"""storage-parameter-priorities.yaml has exactly one valid priority per field of the record.

Reviewer triage: how urgently a field's extracted value needs checking. A new field cannot
land without a priority, and a priority cannot outlive its field.
"""

from __future__ import annotations

from pathlib import Path

import yaml

PRIORITIES = Path(__file__).resolve().parents[1] / "docs" / "design" / "storage-parameter-priorities.yaml"
VALID = {0, 1, 2, 3, "n/a"}


def _priorities() -> dict:
    return yaml.safe_load(PRIORITIES.read_text("utf-8"))


def _fields(record_classes) -> set[str]:
    return {
        f"{name}.{slot}"
        for name, cls in record_classes.items()
        for slot in [*cls.attributes, *cls.slots]
    }


def test_every_field_has_a_priority_and_every_priority_a_field(record_classes):
    listed = {f"{cls}.{field}" for cls, fields in _priorities().items() for field in fields}
    fields = _fields(record_classes)
    assert sorted(fields - listed) == [], "fields with no priority"
    assert sorted(listed - fields) == [], "priorities naming no field"


def test_every_entry_resolves_to_a_slot_of_its_class(record_view):
    unresolved = []
    for cls, fields in _priorities().items():
        if cls not in record_view.all_classes():
            unresolved.append(cls)
            continue
        unresolved += [f"{cls}.{f}" for f in fields if f not in record_view.class_slots(cls)]
    assert unresolved == []


def test_every_priority_is_valid():
    invalid = [
        f"{cls}.{field}: {priority!r}"
        for cls, fields in _priorities().items()
        for field, priority in fields.items()
        # `type(...) is int`, so a YAML `true` is not taken for 1.
        if not ((type(priority) is int and priority in VALID) or priority == "n/a")
    ]
    assert invalid == []
