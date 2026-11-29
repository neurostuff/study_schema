"""The vocabulary manifest: every entry loads, and the legacy strings records carry read back."""

import pytest

from study_schema import vocabularies as v
from study_schema.models import extraction, storage

NAMES = [
    "mondo",
    "onvoc",
    "canonical_task",
    "task_family",
    "task_confidence",
    "condition_atom",
    "condition_axis",
    "condition_kind",
    "condition_expansion",
    "condition_phase",
    "contrast_key",
    "contrast_identity",
    "contrast_kind",
    "contrast_measure",
    "contrast_baseline_type",
    "contrast_set",
    "contrast_set_orientation",
    "medical_role",
    "conditions_missing",
]


def test_the_manifest_loads_with_one_entry_per_name():
    assert [x.name for x in v.vocabularies()] == NAMES


@pytest.mark.parametrize("name", NAMES)
def test_each_entry_is_pinned(name):
    entry = v.vocabulary(name)
    # an external ontology is pinned by its download; a pipeline vocabulary by its source files
    assert entry.download or entry.sources
    assert entry.release
    h = entry.hierarchy
    if h is None:
        return
    assert h.parent_vocabulary is None or h.parent_vocabulary in NAMES
    assert (h.separator is not None) == (h.kind == "prefix")
    assert (h.field is not None) == (h.kind == "field")


def test_the_ontologies_are_downloads():
    assert v.vocabulary("mondo").release == "2026-09-01"
    assert "/releases/2026-09-01/" in v.vocabulary("mondo").download.url
    assert v.vocabulary("onvoc").release == "1.0.0"


@pytest.mark.parametrize("name", ["canonical_task", "task_family"])
def test_the_task_vocabularies_credit_hed_task(name):
    hed = [u for u in v.vocabulary(name).upstream if u.name.startswith("HED-task")]
    assert hed and all(u.commit and u.sha256 and u.license == "MIT" for u in hed)


def test_a_contrast_set_names_its_family():
    families = v.vocabulary("task_family").values
    sep = v.vocabulary("contrast_set").hierarchy.separator
    assert "perceptual_judgment#1589".split(sep)[0] in families


@pytest.mark.parametrize("family", ["auditory_perception", "visual_perception"])
def test_the_inventory_families_records_carry_are_task_families(family):
    assert family in v.vocabulary("task_family").values


def test_a_condition_kind_is_a_condition_kind_or_an_implicit_baseline():
    kinds = {k.value for k in storage.ConditionKind}
    assert set(v.vocabulary("condition_kind").values) == kinds | {"implicit_baseline"}


@pytest.mark.parametrize(
    "key",
    [
        # the commonest key of each baseline type in 500 records, and a family, a stated
        # connectivity method and an unstated one
        "v2|no_contrast|activation|none|none",
        "v2|condition_vs_baseline|activation|hedtsk_rest|active_condition",
        "v2|condition_vs_baseline|activation|tct_bm_bladder_control|implicit",
        "v2|group_by_condition|activation|hedtsk_finger_tapping|rest",
        "v2|condition_vs_baseline|activation|hedtsk_n_back|fixation",
        "v2|condition_vs_condition|activation|tct_face_identity_matching|low_level_control",
        "v2|group_by_condition|activation|family:executive_and_reasoning|fixation",
        "v2|condition_vs_condition|connectivity:Pearson correlation|tct_auditory_stimulation|active_condition",
        "v2|no_contrast|connectivity:unspecified|none|none",
    ],
)
def test_a_contrast_identity_key_is_made_of_its_parts(key):
    version, kind, measure, task, baseline = key.split("|")
    assert version == "v2"
    assert kind in v.vocabulary("contrast_kind").values
    assert baseline in v.vocabulary("contrast_baseline_type").values
    sep = v.vocabulary("contrast_measure").hierarchy.separator
    assert measure == "activation" or measure.split(sep, 1)[0] == "connectivity"
    if task.startswith("family:"):
        assert task.split(":", 1)[1] in v.vocabulary("task_family").values


@pytest.mark.parametrize(
    "legacy, name",
    [
        ("MONDO", "mondo"),
        ("ONVOC", "onvoc"),
        ("astra canonical task", "canonical_task"),
        ("astra task family", "task_family"),
        ("astra condition atom: congruency", "condition_atom"),
        ("astra condition atom", "condition_atom"),
        ("astra condition phase", "condition_phase"),
        ("astra contrast key", "contrast_key"),
        ("ns-pond contrast set fit-ed5ac7b08c20", "contrast_set"),
        ("ns-pond contrast set orientation fit-ed5ac7b08c20", "contrast_set_orientation"),
        ("astra medical role", "medical_role"),
        # what ns-pond's task-design normalizer writes
        ("ns-pond task confidence", "task_confidence"),
        ("condition atom: congruency", "condition_atom"),
        ("condition atom: response_1", "condition_atom"),
        ("condition context: stimulus", "condition_atom"),
        ("ns-pond task factor", "condition_axis"),
        ("ns-pond contrast manipulated", "condition_axis"),
        ("ns-pond condition kind", "condition_kind"),
        ("ns-pond condition expansion", "condition_expansion"),
        ("ns-pond contrast key v2", "contrast_identity"),
        ("ns-pond contrast kind", "contrast_kind"),
        ("ns-pond contrast measure", "contrast_measure"),
        ("ns-pond contrast baseline type", "contrast_baseline_type"),
        ("ns-pond conditions missing", "conditions_missing"),
    ],
)
def test_legacy_strings_read_back(legacy, name):
    assert v.for_legacy(legacy).name == name


@pytest.mark.parametrize(
    "other",
    ["AgeUnit", "astra condition atom: ", "condition atom: ", "ns-pond contrast set", "ns-pond contrast key"],
)
def test_other_strings_are_not_legacy(other):
    assert v.for_legacy(other) is None


def test_an_unknown_name_is_a_key_error():
    with pytest.raises(KeyError):
        v.vocabulary("MONDO")


def test_the_schema_lists_every_name():
    description = extraction.Normalization.model_fields["vocabulary"].description
    assert all(name in description for name in NAMES)
