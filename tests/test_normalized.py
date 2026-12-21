"""The normalization sidecar: the record's root `normalized` list, checked by both artefacts."""

import copy

import pytest
from pydantic import ValidationError

from conftest import load
from study_schema import jsonschema
from study_schema.models import record

MONDO_AD = {
    "path": "description",
    "vocabulary": "MONDO",
    "status": "mapped",
    "value": "MONDO:0004975",
    "label": "Alzheimer disease",
    "item": 0,
    "method": "lexical",
    "mapping_tool": "pondie.normalization.medical_condition 16a42d8",
    "confidence": 1.0,
}


def _record_with(example_paths, *entries):
    data = load(example_paths["record"])
    data["description"] = "Probable Alzheimer's disease; healthy older adults; amnestic MCI"
    data["normalized"] = [copy.deepcopy(e) for e in entries]
    return data


def test_normalized_is_a_root_list_and_no_value_is_wrapped():
    assert "normalized" in record.Study.model_fields
    assert not hasattr(record, "ExtractedValue")
    assert record.Study.model_fields["description"].annotation == (str | None)


def test_a_record_with_normalizations_validates(example_paths):
    validator = pytest.importorskip("jsonschema", reason="optional: JSON Schema validation")
    entries = [
        MONDO_AD,
        {**MONDO_AD, "vocabulary": "ONVOC", "value": "ONVOC:0000176", "label": "Alzheimer's Disease"},
        {"path": "description", "vocabulary": "MONDO", "status": "absent", "item": 1, "mapping_tool": "m"},
        {"path": "description", "vocabulary": "MONDO", "status": "unmapped", "item": 2,
         "head": "mild cognitive impairment", "qualifiers": ["amnestic"], "confidence": 0.88,
         "mapping_tool": "m"},
        {"path": "tasks[0].name", "vocabulary": "canonical task", "status": "mapped",
         "value": "hedtsk_oddball", "rollup": False, "also_read": ["description", "conditions"],
         "mapping_tool": "m"},
    ]
    data = _record_with(example_paths, *entries)
    record.Study.model_validate(data)
    validator.validate(data, jsonschema.load("study-record"))


@pytest.mark.parametrize(
    "change, field",
    [
        ({"status": "guessed"}, "status"),
        ({"confidence": 1.5}, "confidence"),
        ({"item": -1}, "item"),
        ({"mapping_tool": None}, "mapping_tool"),
        ({"vocabulary": None}, "vocabulary"),
        ({"path": None}, "path"),
        ({"path": "groups.0.name"}, "path"),
    ],
)
def test_a_malformed_normalization_is_refused(example_paths, change, field):
    entry = {k: v for k, v in {**MONDO_AD, **change}.items() if v is not None}
    data = _record_with(example_paths, entry)
    with pytest.raises(ValidationError, match=field):
        record.Study.model_validate(data)
    validator = pytest.importorskip("jsonschema", reason="optional: JSON Schema validation")
    with pytest.raises(validator.ValidationError):
        validator.validate(data, jsonschema.load("study-record"))


def test_the_derived_sibling_slots_are_optional():
    assert not record.Group.model_fields["age_unit_normalized"].is_required()
    assert not record.CategoryDistribution.model_fields["category_normalized"].is_required()
