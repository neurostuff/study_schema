"""A multivalued slot's bounds apply to each value, in the models as in the JSON Schema.

pydanticgen puts `ge=` on the list itself, which pydantic cannot apply, so the model refused
every non-empty `echo_time_seconds`; `tools/generate_models.py` moves the bound onto the items.
"""

from __future__ import annotations

import pytest
from pydantic import TypeAdapter, ValidationError

from study_schema.models import record


def _bounded(view):
    for cls in view.all_classes():
        if not hasattr(record, cls):
            continue
        for name in view.class_slots(cls):
            slot = view.induced_slot(name, cls)
            if slot.multivalued and slot.minimum_value is not None:
                yield cls, name, slot.minimum_value


def test_there_are_bounded_lists(record_view):
    assert len(list(_bounded(record_view))) >= 7


def test_each_value_is_held_to_the_bound_and_the_list_is_not(record_view):
    for cls, name, minimum in _bounded(record_view):
        field = getattr(record, cls).model_fields[name]
        adapter = TypeAdapter(field.annotation)
        assert adapter.validate_python([minimum, minimum + 1]) == [minimum, minimum + 1], f"{cls}.{name}"
        with pytest.raises(ValidationError):
            adapter.validate_python([minimum - 1])
