# 0004. Root definition lists are required, `[]` allowed

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decided by:** James Kent
- **Carried out in:** [study_schema#67](https://github.com/neurostuff/study_schema/pull/67)

## Context

A record with no `tasks` key could mean the paper has no tasks or that nobody looked.

## Decision

`groups`, `tasks`, `assessments`, `regions`, `devices`, `acquisitions`, `preprocessings`,
`model_estimations`, `inference_settings` and `measures` are required on `Study`. An empty
list is allowed and means the paper defines none.

## Consequences

- Every writer states every list; pondie fills missing ones with `[]` when it writes a
  record, and pondie-astra does when it expands the compact format.
