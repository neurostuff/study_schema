# 0001. Record decisions as ADRs

- **Status:** Accepted
- **Date:** 2026-12-21
- **Decided by:** James Kent
- **Carried out in:** [study_schema#67](https://github.com/neurostuff/study_schema/pull/67)

## Context

The decisions behind the schema lived in PR descriptions, chat sessions and the prose of
the design notes. A reader asking why a slot is optional, or why evidence is not wrapped
around each value, had to find the PR that changed it. The top level of the repository also
mixed guides, design notes, crosswalks and data files with the package and its tools.

## Decision

Decisions are recorded under `docs/adr/`, one file each, numbered, in the pull request that
carries the decision out. Documentation lives under `docs/`: `guides/` for learning and
filling the schema, `design/` for the reasoning behind its shape, `crosswalks/` for
comparisons with other standards, and `adr/` for decisions. The repository root keeps the
README, the changelog and the package's build files.

## Consequences

- Everything under `docs/` is published to the documentation site by `tools/build_docs.py`.
- Consumers that read a document by its path from a checkout or submodule change that path:
  pondie reads `docs/guides/extraction-readme.md` and `docs/guides/representing-models.md`,
  and ns-validate reads `docs/design/storage-parameter-priorities.yaml`.
- Prose in the schema that names a document (`extraction-readme.md §3`) names it by file
  name and is unchanged.
