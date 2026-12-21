# 0007. Subsets are marks only

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decided by:** James Kent
- **Carried out in:** [study_schema#67](https://github.com/neurostuff/study_schema/pull/67)

## Context

The `mvp` subset could have been used to generate a narrowed schema, which would have been a
third schema to keep in step (0002).

## Decision

`mvp`, `model_extracted` and `deterministic` are marks on attributes. No generator derives a
narrowed schema from them; a consumer that cares reads the marks.

## Consequences

- The full schema is the only schema. A consumer that wants the MVP slice filters on the mark.
