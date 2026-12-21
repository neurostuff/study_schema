"""The record's definition lists must be stated, even when the paper defines none.

Guided decoding drops whatever a schema does not require. Before these were required,
about 1,260 guided records left out their groups, tasks or measures, and an omitted list
read the same as a paper that has none.
"""

import pytest
from pydantic import ValidationError

from conftest import ROOT_LISTS, load, minimal_record
from study_schema import jsonschema
from study_schema.models import record


def test_the_definition_lists_are_required_in_both_artefacts():
    required = set(jsonschema.load("study-record")["$defs"]["Study"]["required"])
    assert set(ROOT_LISTS) <= required
    assert {name for name in ROOT_LISTS if record.Study.model_fields[name].is_required()} == set(ROOT_LISTS)


def test_the_other_lists_stay_optional():
    for name in ("analyses", "tables", "coordinate_sets", "external_datasets", "evidence", "normalized"):
        assert not record.Study.model_fields[name].is_required(), name


def test_an_empty_list_is_a_statement():
    validator = pytest.importorskip("jsonschema", reason="optional: JSON Schema validation")
    data = minimal_record()
    record.Study.model_validate(data)
    validator.validate(data, jsonschema.load("study-record"))


@pytest.mark.parametrize("name", ROOT_LISTS)
def test_an_omitted_list_is_refused(name, example_paths):
    validator = pytest.importorskip("jsonschema", reason="optional: JSON Schema validation")
    data = load(example_paths["record"])
    del data[name]
    with pytest.raises(ValidationError, match=name):
        record.Study.model_validate(data)
    with pytest.raises(validator.ValidationError, match=name):
        validator.validate(data, jsonschema.load("study-record"))


@pytest.mark.parametrize("name", ROOT_LISTS)
def test_a_null_list_is_refused(name, example_paths):
    validator = pytest.importorskip("jsonschema", reason="optional: JSON Schema validation")
    data = load(example_paths["record"])
    data[name] = None
    with pytest.raises(ValidationError, match=name):
        record.Study.model_validate(data)
    with pytest.raises(validator.ValidationError):
        validator.validate(data, jsonschema.load("study-record"))
