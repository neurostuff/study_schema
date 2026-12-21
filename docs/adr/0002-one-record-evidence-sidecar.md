# 0002. One record schema, with evidence as a sidecar keyed by path

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decided by:** James Kent
- **Carried out in:** [study_schema#67](https://github.com/neurostuff/study_schema/pull/67)

## Context

The repository published two schemas for one study. A storage schema held the values; an
extraction schema, generated from it, wrapped every value in an `Extracted<T>` object
carrying its evidence. A map file and a deviations file kept the two in step, and every
consumer converted between them. A slot added to one and not the other was a silent
disagreement, and the generated tree was the largest file in the repository.

## Decision

There is one record schema, `neuroimaging-study.yaml`. Values sit bare in their slots.
Evidence is a sidecar: `Study.evidence` holds one entry per examined slot, keyed by a path
into the record (`analyses[0].effect.cells[1].level`), giving its `extraction_status`,
`value_source`, `unreported_reason`, the evidence `sets` and `unlocated_quotes`.
`Study.normalized` and `Study.extraction_metadata` sit beside it. One pydantic module,
`study_schema.models.record`, and one JSON Schema, `study-record.schema.json`, are generated
from it.

## Consequences

- The extraction tree, its `Extracted<T>` wrappers, the map and the deviations file are
  deleted. A tool that wants values wrapped (pondie's stages) projects its own working
  schema from the record and converts at its file boundaries.
- `evidence` and `normalized` are optional, so a consumer that wants only the values (neurostore
  ingestion) reads the slots and ignores the sidecar. `extraction_metadata` is required.
- Paths are checked: every evidence path must resolve to a slot of the record.
- Every existing record must be re-encoded once (unwrap, emit entries, rename `id`).
