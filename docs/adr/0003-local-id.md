# 0003. Every entity's identifier is `local_id`, named by the extractor

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decided by:** James Kent (the name); provenance mark proposed in #67
- **Carried out in:** [study_schema#67](https://github.com/neurostuff/study_schema/pull/67)

## Context

The storage schema named identifiers `id` and the extraction schema `local_id`, so every
reference changed name between the two. Each `local_id` also carried the `deterministic`
mark, which a consumer reads as "filled by code": pondie's projection dropped identifiers
from what it asked the model to write, though the model is what names them.

## Decision

Every entity's identifier is `local_id`, unique within its list, and references name it.
`stable_id` is a separate slot shared by the entity classes. Identifiers carry neither
provenance mark (`model_extracted` nor `deterministic`): the extractor names them, and no
fact of the paper is extracted into them.

## Consequences

- One name for an identifier in every record, file and consumer.
- `tests/test_field_provenance.py` holds that no identifier is marked as filled by code.
