# 0008. The package keeps its helper modules and the priorities file

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decided by:** James Kent
- **Carried out in:** [study_schema#67](https://github.com/neurostuff/study_schema/pull/67)

## Context

Folding two schemas into one (0002) raised what else the package should drop.

## Decision

`study_schema.keys`, `spaces`, `statistics` and `vocabularies` stay in the package: each is
shared by more than one pipeline repository. The parameter priorities file stays in this
repository, now at `docs/design/storage-parameter-priorities.yaml`, and the checks that it
covers every field moved here from pondie as `tests/test_priorities.py`.

## Consequences

- The checks run where the schema changes, so a new slot without a priority fails here, not
  in pondie's CI.
