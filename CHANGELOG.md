# Changelog

## 0.3.0 (unreleased)

One record schema, with evidence as a sidecar. Breaking for every consumer.

- **One record.** `neuroimaging-study.yaml` (was `neuroimaging-study-storage.yaml`) is the
  record pondie extracts, the pipeline normalizes and neurostore ingests. The generated
  `neuroimaging-study-extraction` tree and the `Extracted<T>` wrappers are gone; values sit
  in their slots bare. `study_schema.models.record.Study` and the `study-record` JSON Schema
  replace `models.extraction` / `extraction-record` and `models.storage` / `storage-study`.
- **Evidence sidecar.** `evidence.yaml` (was `extraction-evidence.yaml`) gives `Study` three
  root lists through the `ExtractedRecord` mixin: `evidence` (one `Evidence` per slot path:
  `extraction_status`, `value_source`, `unreported_reason`, `sets`, `unlocated_quotes`),
  `normalized` (`Normalization`, now with `path`) and `extraction_metadata`. `Evidence.status`
  (`EvidenceStatus`) is dropped: it is derivable from `extraction_status` and `sets`.
- **`local_id` everywhere.** Every entity's identifier is `local_id` (was `id` in storage);
  `stable_id` is a shared slot on the 18 entity classes.
- **Deterministic slots are optional** where the model extracts (`Study.bibliography` was
  required).
- **Definition lists are required**, `[]` allowed: `groups`, `tasks`, `assessments`,
  `regions`, `devices`, `acquisitions`, `preprocessings`, `model_estimations`,
  `inference_settings`, `measures`.
- **Deleted:** `extraction-to-storage.map.yaml`, `extraction-deviations.yaml` (its
  `required_additions` are in `evidence.yaml`, its slot instructions in the slot
  descriptions), `models/storage.py`, `models/extraction.py`, `study_schema.parquet` and the
  `parquet` extra.
- **`study_schema.linkml`:** `RECORD`, `EVIDENCE`, `PAPER_PARSE` (was `EXTRACTION`,
  `STORAGE`, `PAPER_PARSE`).
- **Recommended slots.** Fourteen model-extracted slots that state a fact the paper may not
  give -- `Analysis.prespecification`, `Analysis.spatial_scope`, `Cell.direction`,
  `Region.definition_method`, `Group.species`, `ModelEstimation.model_family`,
  `Statistic.family`, `Measure.family`, `Measure.type`, `Arm.arm_kind`,
  `Timepoint.relation_to_intervention`, `ConnectivityDetails.connectivity_method`,
  `LatentDecompositionDetails.method`, `LatentDecompositionDetails.second_block` -- are
  `recommended` instead of `required`: a record answers each with a value or a
  `not_reported` evidence entry. The JSON Schema lists them per class as `x-recommended`;
  `study_schema.jsonschema.recommended(name)` reads them and
  `study_schema.jsonschema.unanswered(record)` returns the paths answered neither way.
- **Rules read `null` and `[]` as absent** in the published JSON Schema: a rule's
  `value_presence: ABSENT` accepts a slot that is `null` or empty, and `PRESENT` requires a
  value that is neither, so a record the pydantic models wrote (every unset field `null`)
  validates. LinkML's own rendering tests only whether the key is there.
- **`local_id` is not `deterministic`.** The extractor names each entity's `local_id`, so
  the identifier carries neither provenance mark; consumers reading `deterministic` as
  "filled by code" no longer drop it.
- **Bounds apply to each item of a list.** The generated pydantic models put a multivalued
  slot's `minimum_value`/`maximum_value` on each item (`list[Annotated[float, Field(ge=0)]]`)
  instead of on the list, which pydantic rejected at validation (`echo_time_seconds`).
- **Documentation moved under `docs/`:** guides in `docs/guides/`, design notes in
  `docs/design/` (with `storage-parameter-priorities.yaml`), crosswalks in `docs/crosswalks/`,
  and decision records in `docs/adr/`. A consumer reading one of these files from a checkout
  or submodule changes its path; file names are unchanged.
- **The `mvp` subset is removed**, with all 660 of its marks. Nothing read it; field metadata is
  now how a field is filled (`deterministic` / `model_extracted`) and its review priority.
- The paper-parse schema and its generated artefacts are unchanged.
- The field-provenance and parameter-priority checks moved here from pondie, as tests, with
  a check that every evidence path resolves to a slot. CI runs linkml-lint and both
  validators over valid and invalid examples.
