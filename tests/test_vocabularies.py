"""The vocabulary manifest: every entry loads by its name, and nothing else is a name."""

import pytest

from study_schema import vocabularies as v
from study_schema.models import extraction, storage

NAMES = [
    "mondo",
    "onvoc",
    "condition_extension",
    "canonical_task",
    "task_family",
    "task_confidence",
    "condition_atom",
    "condition_axis",
    "condition_kind",
    "condition_expansion",
    "contrast_identity",
    "contrast_kind",
    "contrast_measure",
    "contrast_baseline_type",
    "contrast_direction",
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


def test_a_condition_extension_falls_under_a_mondo_node():
    """A condition MONDO lacks is carried with the MONDO node it falls under, so the normalizer
    can write that node beside it and a MONDO search still finds the group."""
    entry = v.vocabulary("condition_extension")
    assert entry.hierarchy.parent_vocabulary == "mondo"
    assert "mild_cognitive_impairment" in entry.values
    assert entry.sources[0].repository == "neurostuff/pondie"


@pytest.mark.parametrize("family", ["auditory_perception", "visual_perception"])
def test_the_inventory_families_records_carry_are_task_families(family):
    assert family in v.vocabulary("task_family").values


def test_a_condition_kind_is_a_condition_kind_or_an_implicit_baseline():
    kinds = {k.value for k in storage.ConditionKind}
    assert set(v.vocabulary("condition_kind").values) == kinds | {"implicit_baseline"}


@pytest.mark.parametrize(
    "key",
    [
        # the commonest key of each baseline type and of each direction in 500 normalize
        # records (ns-pond#279's structure), and a family, a stated connectivity method and
        # an unstated one
        "v3|no_contrast|activation|none|none|none",
        "v3|condition_vs_baseline|activation|tct_touch_stimulation|implicit|task>baseline",
        "v3|condition_vs_baseline|connectivity:seed_based|hedtsk_rest|active_condition|task>baseline",
        "v3|condition_vs_condition|activation|hedtsk_affective_picture_viewing|low_level_control|none",
        "v3|condition_vs_baseline|activation|tct_motor_imagery|rest|task>baseline",
        "v3|condition_vs_baseline|activation|tct_bm_passive_viewing|fixation|task>baseline",
        "v3|condition_vs_baseline|activation|tct_motor_imagery|rest|baseline>task",
        "v3|correlation|activation|none|none|positive",
        "v3|correlation|activation|none|none|negative",
        "v3|group_difference|activation|none|none|controls>patients",
        "v3|group_difference|activation|none|none|patients>controls",
        "v3|group_by_condition|activation|family:executive_and_reasoning|fixation|none",
        "v3|condition_vs_condition|connectivity:Pearson correlation|tct_auditory_stimulation|active_condition|none",
        "v3|no_contrast|connectivity:unspecified|none|none|none",
    ],
)
def test_a_contrast_identity_key_is_made_of_its_parts(key):
    version, kind, measure, task, baseline, direction = key.split("|")
    assert version == "v3"
    assert kind in v.vocabulary("contrast_kind").values
    assert baseline in v.vocabulary("contrast_baseline_type").values
    assert direction in v.vocabulary("contrast_direction").values
    sep = v.vocabulary("contrast_measure").hierarchy.separator
    assert measure == "activation" or measure.split(sep, 1)[0] == "connectivity"
    if task.startswith("family:"):
        assert task.split(":", 1)[1] in v.vocabulary("task_family").values


@pytest.mark.parametrize(
    "old",
    [
        # what records carried before normalizers wrote manifest names
        "MONDO",
        "astra canonical task",
        "astra task family",
        "astra medical role",
        "condition atom: congruency",
        "condition context: stimulus",
        "ns-pond task factor",
        "ns-pond contrast key v2",
        "ns-pond contrast kind",
        "astra contrast key",
        "ns-pond contrast set fit-ed5ac7b08c20",
    ],
)
def test_a_string_records_carried_before_the_manifest_is_not_a_name(old):
    with pytest.raises(KeyError):
        v.vocabulary(old)


def test_the_schema_lists_every_name():
    description = extraction.Normalization.model_fields["vocabulary"].description
    assert all(name in description for name in NAMES)
