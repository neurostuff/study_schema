"""Every field of the record says how it is filled, and a field filled by code is optional.

`deterministic` and `model_extracted` are the two ways a field gets a value -- by the
pipeline, or by reading the paper. A field marked neither is claimed by nothing: no prompt
asks for it and no derivation owes it. A field marked both would be asked for and derived.

Identifiers and type designators are exempt: no provenance decision applies. An identifier
carries neither mark -- the extractor assigns a `local_id` as structure, and a reader that
drops "code-filled" slots from a model's answer must not drop it. A type designator may be
marked, and several are.
"""

from __future__ import annotations

DETERMINISTIC = "deterministic"
MODEL_EXTRACTED = "model_extracted"


def _own_slots(view, name, cls):
    """The slots a class declares itself, as induced: its attributes, and the slots it
    references other than the evidence add-on's (`stable_id`, which the store mints)."""
    names = [*cls.attributes, *(s for s in cls.slots if view.in_schema(s) != "extraction-evidence")]
    return [view.induced_slot(slot, name) for slot in names]


def _structural(slot) -> bool:
    return bool(slot.identifier or slot.designates_type)


def test_every_field_declares_exactly_one_provenance(record_view, record_classes):
    neither, both, checked = [], [], 0
    for name, cls in sorted(record_classes.items()):
        for slot in _own_slots(record_view, name, cls):
            if _structural(slot):
                continue
            checked += 1
            marks = {DETERMINISTIC, MODEL_EXTRACTED} & set(slot.in_subset or [])
            if not marks:
                neither.append(f"{name}.{slot.name}")
            elif len(marks) > 1:
                both.append(f"{name}.{slot.name}")
    assert checked > 300
    assert neither == [], "marked neither deterministic nor model_extracted"
    assert both == [], "marked both deterministic and model_extracted"


def test_an_identifier_carries_no_mark(record_view, record_classes):
    """The extractor names an identifier, so no provenance mark applies to it."""
    marked = [
        f"{name}.{slot.name}: {slot.in_subset}"
        for name, cls in sorted(record_classes.items())
        for slot in _own_slots(record_view, name, cls)
        if slot.identifier and slot.in_subset
    ]
    assert marked == []


def test_a_field_filled_by_code_is_never_required_where_the_model_extracts(
    record_view, record_classes
):
    """A record straight from the extractor must validate before any derivation runs.

    Classes with no model-extracted field at all -- the bibliography, the licence -- are
    copied whole from the parse and keep their own required fields.
    """
    required = []
    for name, cls in sorted(record_classes.items()):
        slots = [s for s in record_view.class_induced_slots(name)]
        if not any(MODEL_EXTRACTED in (s.in_subset or []) for s in slots):
            continue
        required += [
            f"{name}.{s.name}"
            for s in slots
            if s.required and not _structural(s) and DETERMINISTIC in (s.in_subset or [])
        ]
    assert required == []


def test_the_stable_id_is_the_stores_not_the_extractors(record_view, record_classes):
    for name in record_classes:
        if "stable_id" in record_view.class_slots(name):
            slot = record_view.induced_slot("stable_id", name)
            assert not slot.required, name
