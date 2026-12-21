"""Recommended slots: a fact the source may not state, answered by a value or a `not_reported`.

Making these slots required forced a value the paper did not give; leaving them merely
optional let a record skip them silently. `recommended` plus `unanswered` says what the
extraction must do: answer, one way or the other.
"""

from __future__ import annotations

import copy

import pytest

from conftest import load, minimal_record
from study_schema import jsonschema
from study_schema.models import record

EXPECTED = {
    "Analysis": ("prespecification", "spatial_scope"),
    "Arm": ("arm_kind",),
    "Cell": ("direction",),
    "ConnectivityDetails": ("connectivity_method",),
    "Group": ("species",),
    "LatentDecompositionDetails": ("method", "second_block"),
    "Measure": ("family", "type"),
    "ModelEstimation": ("model_family",),
    "Region": ("definition_method",),
    "Statistic": ("family",),
    "Timepoint": ("relation_to_intervention",),
}


def test_the_recommended_slots_are_the_ones_listed():
    """A slot joins this list by a decision, not by accident: change both together."""
    assert jsonschema.recommended("study-record") == EXPECTED


def test_a_recommended_slot_is_model_extracted_and_not_required(record_view, record_classes):
    wrong = []
    for cls in record_classes:
        for name in record_view.class_slots(cls):
            slot = record_view.induced_slot(name, cls)
            if slot.recommended and (slot.required or "model_extracted" not in (slot.in_subset or [])):
                wrong.append(f"{cls}.{name}")
    assert wrong == []


def _group(**fields):
    return {"local_id": "g1", "name": "Adults", **fields}


def test_an_unset_recommended_slot_is_unanswered():
    instance = minimal_record(groups=[_group()])
    assert jsonschema.unanswered(instance) == ["groups[0].species"]
    record.Study.model_validate(instance)  # the model takes it: the slot is not required


def test_a_value_answers_it():
    assert jsonschema.unanswered(minimal_record(groups=[_group(species="human")])) == []


def test_not_reported_answers_it():
    instance = minimal_record(
        groups=[_group()],
        evidence=[{"path": "groups[0].species", "extraction_status": "not_reported"}],
    )
    assert jsonschema.unanswered(instance) == []


def test_an_extracted_entry_without_a_value_does_not():
    instance = minimal_record(
        groups=[_group()],
        evidence=[{"path": "groups[0].species", "extraction_status": "extracted"}],
    )
    assert jsonschema.unanswered(instance) == ["groups[0].species"]


@pytest.fixture
def example(example_paths):
    return load(example_paths["record"])


def test_the_example_answers_every_recommended_slot(example):
    assert jsonschema.unanswered(example) == []
    assert jsonschema.unanswered(record.Study.model_validate(example)) == []


def test_nested_and_polymorphic_slots_are_reached(example):
    instance = copy.deepcopy(example)
    analysis = instance["analyses"][0]
    analysis["prespecification"] = None
    analysis["effect"]["cells"][1]["direction"] = None
    analysis["details"] = {"details_type": "ConnectivityDetails", "seed_regions": []}
    assert jsonschema.unanswered(instance) == [
        "analyses[0].prespecification",
        "analyses[0].effect.cells[1].direction",
        "analyses[0].details.connectivity_method",
    ]
