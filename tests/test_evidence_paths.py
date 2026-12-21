"""Every `path` in a record's evidence and normalized sidecars names a real slot.

LinkML can check a path's spelling (its `pattern`) but not that it leads anywhere, so this
walks it through SchemaView from the tree root: each segment must be a slot of the class
reached so far, or of one of its subclasses, an item of an inlined list is chosen by
position, and the last segment holds a value or a reference -- never an inlined object, and
never one item of a list.
"""

from __future__ import annotations

import re

import pytest

from conftest import load

SEGMENT = re.compile(r"^([a-z][a-z0-9_]*)(?:\[(\d+)\])?$")


def resolve(view, path: str, root: str = "Study"):
    """The slot `path` ends on, as (class, slot); LookupError naming the first bad segment."""
    candidates = {root}
    parts = path.split(".")
    for position, part in enumerate(parts):
        match = SEGMENT.match(part)
        if not match:
            raise LookupError(f"{path}: {part!r} is not a slot name with an optional [index]")
        name, index = match.groups()
        owners = sorted(c for c in candidates if name in view.class_slots(c))
        if not owners:
            raise LookupError(f"{path}: no slot {name!r} on {' or '.join(sorted(candidates))}")
        slot = view.induced_slot(name, owners[0])
        ranges = [slot.range, *(option.range for option in slot.any_of or [])]
        classes = [r for r in ranges if r in view.all_classes()]
        inlined = bool(classes) and view.is_inlined(slot)
        last = position == len(parts) - 1
        if last:
            if inlined:
                raise LookupError(f"{path}: ends on {name!r}, an inlined object, not a value")
            if index is not None:
                raise LookupError(f"{path}: a list takes one entry for all of it, not one per item")
            return owners[0], name
        if not inlined:
            raise LookupError(f"{path}: {name!r} holds a value or a reference, not an object")
        if bool(slot.multivalued) != (index is not None):
            raise LookupError(f"{path}: {name!r} {'needs' if slot.multivalued else 'takes no'} index")
        candidates = {d for c in classes for d in view.class_descendants(c)}
    raise AssertionError("unreachable")


def _value(record: dict, path: str):
    """The record's value at `path`, or None where any step of it is absent."""
    node = record
    for part in path.split("."):
        name, index = SEGMENT.match(part).groups()
        node = node.get(name) if isinstance(node, dict) else None
        if index is not None:
            node = node[int(index)] if isinstance(node, list) and int(index) < len(node) else None
        if node is None:
            return None
    return node


def test_the_example_records_paths_resolve(record_view, example_paths):
    record = load(example_paths["record"])
    paths = [e["path"] for e in record["evidence"]] + [e["path"] for e in record["normalized"]]
    assert paths
    for path in paths:
        resolve(record_view, path)


def test_the_example_records_evidence_agrees_with_its_values(record_view, example_paths):
    """An `extracted` slot holds a value and a `not_reported` one holds none."""
    record = load(example_paths["record"])
    for entry in record["evidence"]:
        value = _value(record, entry["path"])
        if entry["extraction_status"] == "extracted":
            assert value not in (None, []), entry["path"]
        else:
            assert value in (None, []), entry["path"]
    for entry in record["normalized"]:
        assert _value(record, entry["path"]) is not None, entry["path"]


def test_the_example_records_evidence_has_one_entry_per_path(example_paths):
    paths = [e["path"] for e in load(example_paths["record"])["evidence"]]
    assert len(paths) == len(set(paths))


@pytest.mark.parametrize(
    "path, slot",
    [
        ("description", ("Study", "description")),
        ("hypothesis", ("Study", "hypothesis")),
        ("groups[0].enrolled_count", ("Group", "enrolled_count")),
        ("groups[0].arm", ("Group", "arm")),  # a reference
        ("acquisitions[1].repetition_time_seconds", ("MRI", "repetition_time_seconds")),
        ("analyses[0].effect.cells[1].direction", ("Cell", "direction")),
        ("analyses[0].details.decoded_variable", ("DecodingDetails", "decoded_variable")),
        ("analyses[0].details.classes[0].condition", ("DecodingClass", "condition")),
        ("design.arms[0].arm_kind", ("Arm", "arm_kind")),
    ],
)
def test_a_path_resolves_to_its_slot(record_view, path, slot):
    assert resolve(record_view, path) == slot


@pytest.mark.parametrize(
    "path, problem",
    [
        ("groups[0].colour", "no slot 'colour'"),
        ("groups[0]", "inlined object"),
        ("design", "inlined object"),
        ("groups.name", "needs index"),
        ("design[0].description", "takes no index"),
        ("hypothesis[0]", "one entry for all of it"),
        ("groups[0].arm.name", "not an object"),
        ("groups[0].Name", "not a slot name"),
    ],
)
def test_a_bad_path_is_refused(record_view, path, problem):
    with pytest.raises(LookupError, match=re.escape(problem)):
        resolve(record_view, path)


def test_every_extracted_slot_the_old_wrapper_covered_is_addressable(record_view, record_classes):
    """Each model-extracted slot holding a value is a path's possible last segment."""
    unreachable = []
    for name in record_classes:
        for slot in record_view.class_induced_slots(name):
            if "model_extracted" not in (slot.in_subset or []):
                continue
            ranges = [slot.range, *(o.range for o in slot.any_of or [])]
            if any(r in record_view.all_classes() for r in ranges) and record_view.is_inlined(slot):
                continue
            try:
                resolve(record_view, slot.name, root=name)
            except LookupError as error:
                unreachable.append(str(error))
    assert unreachable == []
