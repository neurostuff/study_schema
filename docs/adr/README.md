# Architecture decision records

Each file here records one decision made while developing the schema: what was decided, the
situation that forced it, and what it changed for the repositories that read the schema. A
record is written when the decision is made, in the pull request that carries it out, so a
reader can find why the schema is shaped a given way without searching closed PRs.

The longer reasoning behind the schema's shape, written before these records were kept, is
in [the design notes](../design/storage-schema-design-notes.md).

## Adding one

Copy [the template](template.md) to the next free number, `NNNN-short-title.md`, and fill it
in. Write the decision as the rule it sets ("every entity's identifier is `local_id`"), not
as a discussion. A record is not edited once accepted, except to change its status: a
decision that is reversed gets a new record, and the old one is marked superseded by it.

Status is one of **Proposed** (in an open PR, not yet agreed), **Accepted**, **Superseded by
NNNN** or **Rejected**. *Decided by* names who made the call.

## Records

| # | Decision | Status |
|---|---|---|
| [0001](0001-record-decisions.md) | Record decisions as ADRs | Accepted |
| [0002](0002-one-record-evidence-sidecar.md) | One record schema, with evidence as a sidecar keyed by path | Accepted |
| [0003](0003-local-id.md) | Every entity's identifier is `local_id`, named by the extractor | Accepted |
| [0004](0004-definition-lists-required.md) | Root definition lists are required, `[]` allowed | Accepted |
| [0005](0005-recommended-slots.md) | Facts a paper may not state are recommended, not required | Accepted |
| [0006](0006-absent-means-null-or-empty.md) | Schema rules read `null` and `[]` as absent | Proposed |
| [0007](0007-subsets-are-marks.md) | No `mvp` subset; the provenance subsets are marks only | Accepted |
| [0008](0008-what-the-package-keeps.md) | The package keeps its helper modules and the priorities file | Accepted |
