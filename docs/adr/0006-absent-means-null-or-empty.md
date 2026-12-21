# 0006. Schema rules read `null` and `[]` as absent

- **Status:** Proposed
- **Date:** 2026-12-21
- **Decided by:** proposed in #67, for James Kent
- **Carried out in:** [study_schema#67](https://github.com/neurostuff/study_schema/pull/67)

## Context

LinkML renders a rule's `value_presence: ABSENT` as "the key is not there". The pydantic
models write every unset field as `null`, so every record they wrote broke the `Analysis`
and `InferenceSettings` rules: a whole-brain analysis with `regions: null` failed a rule
that `regions` be absent.

## Decision

In the published JSON Schema, `ABSENT` accepts a slot that is missing, `null` or an empty
list, and `PRESENT` requires a value that is none of these. `tools/generate_models.py`
rewrites the rules this way after generation.

## Consequences

- A record round-tripped through `study_schema.models.record.Study` validates.
- The LinkML validator keeps LinkML's reading, so `tools/validate_examples.py` strips nulls
  before its LinkML pass.
