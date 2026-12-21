"""An enum value's parent, the coarser value its LinkML `is_a` names, read from the
generated JSON Schemas."""

import pytest

from study_schema.jsonschema import load, value_children, value_parents

MODALITY_PARENTS = {
    "fMRI": "MRI",
    "sMRI": "MRI",
    "dMRI": "MRI",
    "MRS": "MRI",
    "iEEG": "other",
    "CT": "other",
    "physiological": "other",
}


def test_modality_values_name_their_parents():
    name = "study-record"
    assert value_parents(name, "Modality") == MODALITY_PARENTS
    assert value_children(name, "Modality") == {
        "MRI": ("fMRI", "sMRI", "dMRI", "MRS"),
        "other": ("iEEG", "CT", "physiological"),
    }


def test_a_parent_and_its_children_are_values_of_the_enum():
    values = set(load("study-record")["$defs"]["Modality"]["enum"])
    assert set(MODALITY_PARENTS) | set(MODALITY_PARENTS.values()) <= values


def test_an_enum_whose_values_refine_nothing_has_no_parents():
    assert value_parents("study-record", "LicenseId") == {}
    assert value_children("study-record", "LicenseId") == {}


def test_an_unknown_enum_is_an_error():
    with pytest.raises(KeyError):
        value_parents("study-record", "NoSuchEnum")
