"""The evidence sidecar: bare values in the record, one root `evidence` entry per slot path."""

import copy

import pytest
from pydantic import ValidationError

from conftest import load
from study_schema import jsonschema
from study_schema.models import record


def test_no_value_is_wrapped():
    assert not [name for name in vars(record) if name.startswith("Extracted") and name != "ExtractedRecord"]
    assert record.Group.model_fields["name"].annotation is str


def test_the_sidecars_sit_on_the_root_only():
    sidecars = {"evidence", "normalized", "extraction_metadata"}
    for name, model in vars(record).items():
        if isinstance(model, type) and hasattr(model, "model_fields") and name not in ("Study", "ExtractedRecord"):
            assert not sidecars & set(model.model_fields), name


def test_the_example_record_validates_in_both_artefacts(example_paths):
    validator = pytest.importorskip("jsonschema", reason="optional: JSON Schema validation")
    data = load(example_paths["record"])
    assert data["evidence"] and data["normalized"]
    record.Study.model_validate(data)
    validator.validate(data, jsonschema.load("study-record"))


def test_spans_point_into_the_text_they_quote(example_paths):
    text = (example_paths["bundle"] / "processed" / "pubget" / "text.txt").read_text("utf-8")
    for entry in load(example_paths["record"])["evidence"]:
        for evidence_set in entry.get("sets") or []:
            for span in evidence_set["spans"]:
                assert text[span["start_char"]:span["end_char"]] == span["text"], entry["path"]


@pytest.mark.parametrize(
    "change, field",
    [
        ({"extraction_status": "maybe"}, "extraction_status"),
        ({"value_source": "inferred"}, "value_source"),
        ({"unreported_reason": "forgot"}, "unreported_reason"),
        ({"unlocated_quotes": 0}, "unlocated_quotes"),
        ({"status": "present"}, "status"),  # the old wrapper's field, now derivable
    ],
)
def test_a_malformed_entry_is_refused(example_paths, change, field):
    data = load(example_paths["record"])
    data["evidence"][0] = {**copy.deepcopy(data["evidence"][0]), **change}
    with pytest.raises(ValidationError, match=field):
        record.Study.model_validate(data)
    validator = pytest.importorskip("jsonschema", reason="optional: JSON Schema validation")
    with pytest.raises(validator.ValidationError):
        validator.validate(data, jsonschema.load("study-record"))


def test_the_extraction_metadata_is_required(example_paths):
    data = load(example_paths["record"])
    del data["extraction_metadata"]
    with pytest.raises(ValidationError, match="extraction_metadata"):
        record.Study.model_validate(data)
