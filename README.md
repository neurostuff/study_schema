# Schemas

This repository is the schema: LinkML YAML, the evidence add-on that goes with it, and the
prose that says how to read a paper into it. The Python here is generated from that YAML --
the `study-schema` package, which hands the contracts to every repository that produces or
consumes them (see [The contracts as a package](#the-contracts-as-a-package)) -- plus four
small rule modules (`keys`, `spaces`, `statistics`, `vocabularies`) that three repositories
must apply identically. Nothing here transforms a record from one shape into another: there
is one shape.

The LinkML lives under `src/study_schema/linkml/`:

| File | What it is |
|---|---|
| `neuroimaging-study.yaml`, `neuroimaging-study/` | The study record: everything we might ever want to represent about one paper. The source of truth, never narrowed in place |
| `evidence.yaml` | The evidence sidecar the record imports: evidence, normalizations and pipeline provenance, keyed by slot path |
| `neuroimaging-paper-parse.yaml`, `neuroimaging-paper-parse/` | The parsed paper and coordinate parse ingestion hands downstream |

## One record, with evidence beside it

pondie extracts a study record, the pipeline adds evidence and normalizations to it, and
neurostore ingests it. All three read and write the same classes: `Study` and everything it
holds. Values sit in their slots bare --

```json
{"groups": [{"local_id": "g1", "name": "participants", "species": "human", "enrolled_count": 20}]}
```

-- and what is known about each value sits in root lists, keyed by the slot's path from the
root:

```json
{"evidence": [
  {"path": "groups[0].enrolled_count", "extraction_status": "extracted", "value_source": "reported",
   "sets": [{"source": "model_quote", "spans": [{"text": "Twenty participants", "start_char": 115, "end_char": 134}]}]},
  {"path": "groups[0].age_mean", "extraction_status": "not_reported", "unreported_reason": "outside_text"}
]}
```

| Root list | One entry per | Written by |
|---|---|---|
| `evidence` | slot the extractor examined: whether a value was found (`extraction_status`), how it relates to the source (`value_source`), why there is none (`unreported_reason`), the supporting spans (`sets`) | the evidence pass |
| `normalized` | normalizer reading of a value onto a vocabulary (`Normalization`), several per path when a list's items or a value's heads normalize separately | the normalization pass |
| `extraction_metadata` | record: model, prompt version, text hash, section index | the extractor |

A path is slot names joined by `.`, with an inlined list's item chosen by position:
`analyses[2].effect.cells[1].direction`. It ends on a slot holding a value or a reference,
never on an inlined object, and a multivalued slot such as `hypothesis` takes one entry for
the whole list. A slot examined and found absent is left out of the record and has an entry
with `extraction_status: not_reported`; a slot with no entry was not examined, or was
filled by code. LinkML checks a path's spelling but not that it names a slot, so
`tests/test_evidence_paths.py` walks every path in the examples through SchemaView.

Four rules keep one record valid at every stage:

- **A field filled by code is optional.** Every field is marked `deterministic` or
  `model_extracted` (below). A deterministic field -- `Group.is_healthy`,
  `Study.outcome_summary`, `Study.bibliography` -- is never required on a class the model
  extracts into, so a record straight from the decoder validates before any derivation
  runs. Classes copied whole from the parse, such as `Bibliography`, keep their own
  required fields.
- **A fact the paper may not state is recommended, not required.** `Analysis.prespecification`,
  `Cell.direction`, `Region.definition_method` and eleven more are answered with a value or a
  `not_reported` evidence entry; `study_schema.jsonschema.unanswered(record)` finds the ones
  answered neither way (see *Recommended slots* below).
- **The definition lists are required.** `groups`, `tasks`, `assessments`, `regions`,
  `devices`, `acquisitions`, `preprocessings`, `model_estimations`, `inference_settings` and
  `measures` must be present, `[]` when the paper defines none. Guided decoding drops what a
  schema does not require, and before this about 1,260 records silently omitted them.
- **Entities are keyed by `local_id`.** It is the LinkML identifier everywhere and every
  reference resolves through it; the store's database ids stay outside the schema.
  `stable_id` is the UUID the store mints the first time it sees an entity, so a re-run
  matches the same one.

## Per-field metadata

Three axes annotate the record's fields, and they deliberately do not collapse into one. A
field can be filled deterministically and still be outside the MVP, or be low priority and
inside it.

| Axis | Where it lives | Question it answers |
|---|---|---|
| Does a release represent this field? | `in_subset: [mvp]` | Is this in the MVP? |
| How does the field get filled? | `in_subset: [deterministic]` or `in_subset: [model_extracted]` | Does code fill it — API lookup, local store, derived value, generated identifier — or does a language model read it out of the source? |
| How urgently does a human review it? | `storage-parameter-priorities.yaml`, keyed `Class.field` → `0`–`3` or `n/a` | Reviewer triage order |

The subsets are declared in `neuroimaging-study/subsets.yaml` and marked on the attribute
itself:

```yaml
      publication_year:
        in_subset: [mvp, deterministic]
        range: integer
      design:
        in_subset: [mvp, model_extracted]
```

Identifiers and type designators are structural rather than either, and exempt. `mvp` is a
mark only: no generator derives a narrowed schema from it, and none will be written until a
consumer needs one. A class has no mark of its own; it would survive a slice when a marked
attribute's range points at it.

The tests enforce the other two axes: `tests/test_field_provenance.py` fails on a field
marked neither or both, or on a deterministic field required where the model extracts, and
`tests/test_priorities.py` fails when a field has no priority, a priority names no slot
(resolved through SchemaView), or a priority is not `0`–`3` or `n/a`.

## The paper-parse schema

`neuroimaging-paper-parse.yaml` and `neuroimaging-paper-parse/` hold the two artifacts the
ingestion workflow hands downstream, as contracts both sides validate against:

| Class | Producer | Consumers |
|---|---|---|
| `ParsedPaper`: the text every offset addresses, tables row by row, bibliography, `is_meta_analysis` | ns-pond-ingestion-workflow (extract, metadata, triage) | the workflow's coordinate stages, pondie, neurostore |
| `CoordinateParse`: points grouped into keyed analyses, with roles and sign splits | ns-pond-ingestion-workflow (analyses, resolve, space); pondie for a revision | pondie, neurostore |

They live here rather than as a NIMADS extension because the study record points into
them: evidence spans address `ParsedPaper.text_sha256`, and `CoordinateSet.local_id` is a
`CoordinateParse` key. NIMADS stays the meta-analysis
interchange. A `ParsedPoint`'s `coordinates`, `space` and `values` carry NIMADS's names and
meaning, so projecting a parse onto a studyset is a field copy.

What each side may rely on:

- **One shape for every source.** PMC, Europe PMC, pubget, Elsevier, ACE and PDF all emit
  a `ParsedPaper`, so a consumer never branches on where a paper came from.
- **A preprint is not its version of record.** The header's `doi`, `pmid` and `pmcid` name
  the version of record. A preprint server's DOIs, each with its `PreprintServer`, and
  PubMed's and PMC's records of the preprint are kept beside them in `preprint_dois`,
  `preprint_pmids` and `preprint_pmcids`. Any other DOI, PMID or PMCID of the work, neither the version of
  record's nor a preprint's, goes in `alternative_dois`, `alternative_pmids` or
  `alternative_pmcids`: another version (an eLife paper's `.1`, `.2`), a duplicate PubMed
  record, a second PMC record, a Crossref alias, a DOI from before a publisher move. A
  preprint server's DOI stays in `preprint_dois` even when Crossref lists it as a version,
  and an eLife reviewed preprint with no version of record yet has its base DOI and `.k` DOIs
  there (server `elife`) with `doi` empty. An identifier appears in one slot of an
  `ArticleIdentifiers` only, DOIs compared case-insensitively; LinkML cannot state that
  across fields, so `check_paper` and `check_revision` do.
  `publication_status` states which the paper has
  (`published` or `preprint`). The upload pointer `neurostore_base_study_id` is the
  header's own, not an identifier of the paper.
- **A licence belongs to a copy.** A copy is four facts: where it is hosted (`route`), which
  version it is (`version`: `vor`, `am`, `submitted`), its own `license`, and, for a copy we
  hold, how we obtained it (`access`: `public`, `tdm_grant`, `unrecorded`).
  `ParsedPaper.text_copy` is the copy the text was read from; `ParsedPaper.reported_copies`
  are copies a source lists and we do not hold. Copies are the parse's alone: the record
  holds no copy. `Bibliography.license` is the paper's
  licence: the version of record's, or the preprint's while `publication_status` is
  `preprint`. A licence names its `license_id` (OpenAlex's licence slugs, `cc-by` and the
  rest) and its `determination`: `stated` by a named source, or `assumed` all rights reserved when
  every source that could state one answered and none did. A text-mining grant is an
  access, not a licence: a PMC author manuscript under `TDM` terms is `pmc` / `am` /
  `tdm_grant` with its own all-rights-reserved licence, and the article's CC licence sits
  in `Bibliography.license` beside it.
- **Whether a text may be passed on is derived, never stored.**
  `study_schema.licensing` reads the `redistributable` annotation of `LicenseId` and the
  `redistribution` annotation of `CopyAccess`, one function per question. The text follows
  its copy: `text_may_be_redistributed(text_copy)` takes the held copy, so its access is
  always weighed. The abstract follows the paper:
  `abstract_may_be_redistributed(bibliography.license)`, and
  `Bibliography.abstract_provider` names where the abstract came from. Anything a function
  does not recognise as permitted -- no licence, an unknown licence id or access, a
  redistributable licence nobody stated -- is refused.
  Counting every CC licence as redistributable, NC and ND included, is this project's
  policy, not legal advice; `other`, which holds Elsevier's open-access user licence, is
  refused on purpose. A missing abstract or licence statement is null, never `""`.
- **The bibliography is defined once, and never extracted.** `Bibliography` (title,
  authors, journal, year, abstract, PubMed types, the paper's licence, corrections) and
  `ArticleIdentifiers` live in the record schema's `bibliography` module, and the parse
  imports them. The record holds the parsed paper's two objects unchanged, as
  `Study.bibliography` and `Study.identifiers`, both deterministic and copied whole at
  ingestion, so no field has a second definition or a translation rule. A model is never
  asked for a bibliographic fact, and pondie skips a paper whose `is_meta_analysis` is true. Language
  and publication types come only from the parsed paper, which ingestion fills from
  PubMed, so a criterion on either (English only, no reviews) is answered by joining the
  record to its parse through `parse_id`; neurostore persists neither.
- **Keys come from what was extracted, not where it was read.** An analysis is
  `analysis#<h>`, where `h` hashes its normalized name, its space and its sorted points
  (coordinates and values); `ParsedAnalysis.key` gives the recipe. The same analysis read
  from two sources, such as a table and its HTML copy, reaches one key; differently named
  analyses with identical points keep two. A contrast a table lists as "n.s." hashes its
  name and space alone. A re-run that extracts the same content reaches the same key, and
  claims stored against it carry over; a rename or a changed point is a new key.
- **A sign split is declared.** Both halves carry `split{half, rule}`, `half` being
  `original` (the analysis as named) or `inverse` (the reversed contrast); the inverse half's
  `original_analysis` is the original's key. Points with a negative value, of any kind, form
  the inverse half. Points with only p, F or chi-square values, or none, are unsigned and join
  the original half. pondie extracts the original and derives the inverse, which carries
  `mirror_of`.
- **Grouping is a proposal; pondie's verdict overrides it.** When pondie
  disagrees, it writes a revision: a complete `CoordinateParse` with `revision_of` set and
  one `AnalysisVerdict` per original analysis (accept, relabel, edit, split, merge, omit, each
  with a reason and evidence). Accepted and relabelled analyses keep their keys. An edit
  corrects a single analysis's points, so its key changes. An edit, split or merge copies the
  claims and votes stored against the old keys to their replacements, each copy noting where it came from; the revised version is
  kept unchanged as history and left out of projections (`AnalysisVerdict` gives the rules).
  Region, seed and target sets given only as definitions are relabelled `anchor` and become
  CoordinateSets in the record, not Analyses with statistics.
- **Uploads are asymmetric.** neurostore accepts a parse alone, a parse with a record, a
  record alone against a parse already stored (every verdict accept), or a revision with a
  record. A revision is stored as a new version of the paper's analyses
  and supersedes the parse it revises; the record always names the `parse_id` it was
  extracted against.
- **Nothing is edited in place.** A parse is never rewritten by its reader; disagreement
  is a revision.
- **Absence is stated, never inferred.** A paper the parse ran on always has a
  `CoordinateParse`, even with no analyses, and `tables` says what reading each table
  found: coordinates, contrasts listed without coordinates, no coordinates at all, or not
  read (triage, a person). `text_sweep` says whether the search of the text was complete.
  An analysis with no points is a contrast the paper names but prints no coordinates for.
  pondie extracts a paper when its parse has coordinates or contrasts listed without them;
  a paper whose nulls are stated only in prose is not sent, for cost. Within an extracted
  paper, pondie adds what the parse could not see -- a null stated only in prose, a
  figure-only result -- with an `add` verdict in a revision, so every analysis the record
  describes has a parse key.
- **A study with no analyses, or only null ones, is described, not dropped.** The record
  says which with `Study.result_reporting` (`analyses_reported`, `no_analyses_reported`,
  `analyses_reported_elsewhere`) and each `Analysis.outcome`; `Study.outcome_summary` is
  derived from them (`some_significant_effects`, `only_null_effects`, `no_analyses`,
  `undetermined`).
- **Null analyses reach the meta-analysis.** An analysis with no coordinates is carried
  into the studyset with its outcome, not dropped for lacking points, so the estimators
  whose result depends on how many studies found nothing (MKDAChi2, CBMR) can count them.
- **One analysis is one test, with every value that describes it.** A point carries the
  test statistic and its companions -- p values with their correction, the cluster's p --
  in `values`, each with a `level` (peak or cluster). A different test is a different
  analysis, even on the same rows: an omnibus F and its directional post-hoc t are two.
  `thresholds` holds every level the paper states (a voxel height and a cluster
  correction together), so pondie copies them into InferenceSettings rather than
  re-reading them. Where the record's single `multiple_comparison_method` cannot hold two
  levels, the parse keeps both.
- **Roles are set by the ingestion workflow and audited by pondie.** The `roles` classifier
  stage sets `role`, `anchor_kind`, `from_prior_study` (a flag beside the role, not a
  role), `role_confidence` and `role_source`. Role is required and set there, after
  analysis identification. It is the ingestion workflow's proposal: pondie's accept
  confirms it and relabel overrides it with a reviewed correction that wins. The extractors
  never propose a role.
- **Retracted papers are marked and excluded by default.** `Bibliography.corrections`
  carries the retraction notice; a studyset leaves the paper out unless a filter asks for
  it.

Not done yet:
- Neither the workflow nor pondie writes or reads these artifacts.

## The contracts as a package

Three artifacts cross a repository boundary, and each has one definition here. The
`study-schema` Python package carries them as pydantic models and JSON Schemas generated from
the YAML, so a producer and a consumer cannot hold different copies of a contract:

| Contract | Written by | Read by | Model | JSON Schema |
|---|---|---|---|---|
| Parsed paper | ingestion | pondie, the ingester | `study_schema.models.paper_parse.ParsedPaper` | `parsed-paper` |
| Coordinate parse, original or revision | ingestion; pondie for a revision | pondie, the ingester | `study_schema.models.paper_parse.CoordinateParse` | `coordinate-parse` |
| Study record | pondie, then the evidence and normalization passes | the ingester, neurostore | `study_schema.models.record.Study` | `study-record` |

The studyset neurostore hands compose-runner and NiMARE is NIMADS, which neurostore's OpenAPI
already specifies; it is not repeated here.

```bash
pip install "study-schema @ git+https://github.com/neurostuff/study_schema@v0.3.0"            # models + JSON Schema
pip install "study-schema[layouts] @ git+https://github.com/neurostuff/study_schema@v0.3.0"   # + file layouts
```

```python
from study_schema.models.paper_parse import CoordinateParse
parse = CoordinateParse.model_validate_json(path.read_bytes())
```

**The LinkML itself.** The YAML ships inside the package under `study_schema.linkml`, so a consumer that needs the source reads it from the installed copy rather than from a checkout: `study_schema.linkml.RECORD`, `EVIDENCE` and `PAPER_PARSE` are `pathlib.Path`s to the top-level schemas, which import their modules by relative path, and `study_schema.linkml.RECORD.parent` is the directory they sit in. `storage-parameter-priorities.yaml` is reviewer triage data and is not packaged. `tools/generate_models.py` reads the same files, so the copy a consumer holds is the one the committed models were generated from.

**Pinning.** Consumers pin a tagged release, `study-schema @ git+https://github.com/neurostuff/study_schema@v<version>`, rather than a commit or a submodule, so every repository reads one version of the record at a time.

**Reference properties.** A string property that holds another entity's `local_id` carries `"x-reference": "<TargetClass>"` on the property itself, beside its `type`; for a multivalued slot that property is the array, not its `items`. The keyword is set from the LinkML induced slots, so `is_a` and `slot_usage` apply, and only where the range class has an identifier and the slot is not inlined. JSON Schema validators ignore it, and `study_schema.jsonschema.references(name)` returns the same relationships as `Reference(cls, slot, target, multivalued)` named tuples, sorted by class and slot.

**Unique keys.** A class with a LinkML `unique_keys` carries `"x-unique-keys": [[slot, ...], ...]` on its definition, its own keys first and then inherited ones with each key's slots in declared order, and `study_schema.jsonschema.unique_keys(name)` returns them as a dict from class to tuples of slot names.

**Recommended slots.** A class with slots marked LinkML `recommended: true` carries `"x-recommended": [slot, ...]` on its definition. Each is a fact the paper may not state; the record answers it with a value or with an evidence entry for its path stating `extraction_status: not_reported`, and since JSON Schema cannot say "or" the slot itself is optional. `study_schema.jsonschema.recommended(name)` returns the lists, and `study_schema.jsonschema.unanswered(record)` returns the paths of recommended slots a record answers neither way.

**Property order.** Each object's `properties` follow the LinkML's declared slot order, inherited slots included, rather than alphabetical order.

Every model forbids fields its schema does not declare, so a file written against another
version fails where it is read, naming the field, instead of losing what the reader does not
recognise. Each model module records the schema version it was generated from as `version`,
and every paper-parse artifact states the version it was written against in its header.

**Where the files sit.** `study_schema.layouts` declares the file layout of the two trees the
contracts travel in, as [pyarty](https://github.com/jdkent/pyarty) bundles that read straight
into the models and write back byte for byte:

    <corpus>/<study_id>/parse/parsed_paper.json        ParsedPaper           ingestion writes
    <corpus>/<study_id>/parse/coordinate_parse.json    CoordinateParse       ingestion writes
    <run>/records/<study_id>.extraction.json           record Study          pondie writes
    <run>/revisions/<study_id>.coordinate_parse.json   CoordinateParse       pondie writes

Only those files are the contract; a read ignores everything else in either tree, so
ingestion's own `stage1/` and `processed/` files and pondie's payloads stay theirs to change.
A revision lives with the run that made it, not in the corpus: a reader never writes its
inputs. The layouts need a pyarty that reads pydantic payloads (`File[Model]`).

**What one file cannot say.** A model checks a file; `check_paper`, `check_revision` and
`check_run` check how files agree -- a parse addresses the same text as its paper, every key is
the one its name, space and points derive, and a revision gives a verdict for every analysis it
revises and accounts for every analysis it introduces. `study_schema.keys` is the key rule
itself, so ingestion and pondie mint keys with the same code rather than two copies of a
sentence.
`study_schema.spaces.normalize_space` is the same for coordinate spaces: it folds any stated
space to `ReportedSpace`'s `MNI`, `TAL` or `OTHER`, or to none when nothing (or both) is stated,
so ingestion, pondie and neurostore read "Talairach & Tournoux 1988" the same way.

**Vocabularies.** A record's `normalized` entries name the vocabulary each value was placed
on, and `src/study_schema/vocabularies.json` pins the release of every vocabulary whose ids
land there: MONDO and ONVOC, and the pipeline's own canonical tasks, task families and the
confidence in a task, condition atoms, axes, kinds and name expansions, contrast identity
keys and their kinds, measures and baseline types, medical roles, and the flag on a task
missing conditions. The rule is that a `Normalization.vocabulary` is a manifest name (`mondo`,
`canonical_task`, ...) or an enum this schema defines (`AgeUnit`, `ConditionRole`, `RiskBasis`), and its `value` resolves
against the release the manifest pins. Each entry gives the release, a download URL and
sha256 for an external ontology or the source file, commit and sha256 for a vocabulary
defined in pipeline code, where an id's parent comes from (`is_a`, `skos:broader`, a field,
or the id's prefix, as in `<axis>:<value>`), and under `upstream` the
vocabularies its ids or names are borrowed from. The `hedtsk_*` tasks and 19 of the 26 task
families are [HED-task](https://www.hedtags.org/hed-task)'s (MIT), pinned to the
`hed-standard/hed-task` commit ns-pond's copy was taken from.
`study_schema.vocabularies.vocabulary(name)` returns one entry; any other string is a
`KeyError`. A reader that loads an ontology loads the release named
here, so its ancestors and the normalizer's mapping agree. Moving a release is a change to
this file, and the normalizer re-maps everything when the pin reaches it.

**Examples.** `examples/` holds one paper and one run: a table whose ingestion parse is a
single mixed-sign analysis, pondie's revision that splits it by sign and adds the null
result the text states, and the study record for it, with evidence spans into the paper's
text. `examples/records/invalid/` holds records both validators refuse: a definition list
omitted, a value wrapped the old way, an evidence entry without a status or with a
malformed path, a set without spans, a malformed `stable_id`. The tests read them through every model, JSON Schema and layout, and
the checks must find nothing wrong with them. `examples/identifiers/` holds header
identifiers for a preprint-only paper and for a published paper with a preprint DOI, and
under `invalid/` two the models refuse: one without `publication_status`, one with a preprint
DOI that names no server. The example paper's text is an open PMC copy. `examples/licenses/`
holds the copy and bibliography of a text-mining-only PMC manuscript of a CC BY-NC article,
a preprint-only paper, and a paper nobody states a licence for, and under `invalid/` the
shapes the models or the JSON Schema refuse, `publisher-tdm` as a licence id among them.
The JSON Schema enforces the schema's LinkML rules (an assumed licence names no source, an
abstract names its provider, a copy names a preprint server exactly when it is on one); the
pydantic models do not evaluate rules, so a producer and a consumer of a parse validate it
against `study_schema.jsonschema` at their boundary.

**Regenerating.** The generated files are committed, so installing the package needs no
LinkML. After changing the YAML:

```bash
pip install -e ".[generate,test]" jsonschema
python tools/generate_models.py           # rewrite src/study_schema/{models,jsonschema}
python tools/generate_models.py --check   # fails if they are out of date
python tools/validate_examples.py         # valid examples pass, examples/records/invalid fail
linkml-lint -c .linkmllint.yaml --ignore-warnings src/study_schema/linkml/
pytest
```

## Tests

The schema tests itself: CI installs this package alone, with no consumer repository, and
runs linkml-lint, the generated-file check, both validators over the examples, `pytest` and
the docs build. `pytest` covers the generated models and JSON Schemas, the rule modules, the
field-provenance marks, the priority inventory, the evidence paths and the required
definition lists. A separate, non-blocking job runs pondie's schema-facing tests against
the commit, as an early warning rather than a gate.

The Label Studio review layer lives in the
[ns-validate](https://github.com/neurostuff/ns-validate) repo, which reads the schema and
the priority inventory from here.


## Documents

| File | What it holds |
|---|---|
| [schema-tutorial.md](schema-tutorial.md) | The course: twelve chapters teaching the whole schema — what every entity is for, what each field holds and what it must not be confused with, the rules for filling a record, and the reasoning steps to take when a paper is ambiguous. Start here if you are new to the schema; the documents below are the references it teaches from |
| [extraction-readme.md](extraction-readme.md) | Rules the schema cannot state: the gates that skip a paper, extraction conventions, the evidence sidecar, validator invariants, ingestion's responsibilities, and known limits |
| [storage-schema-design-notes.md](storage-schema-design-notes.md) | Why the record schema is shaped the way it is |
| [analysis-entities.md](analysis-entities.md) | What each entity around an analysis is called, what owns it, and what points at what: the three layers, a crosswalk from the words papers use, and the joins a synthesis reads a record back out through. Start here before representing-models.md |
| [representing-models.md](representing-models.md) | How to put a reported analysis into the schema: which facts belong to the model and which to the contrast, where each class's job ends, and what to do when a paper does not divide things the way the schema does. Its YAML fragments and the worked records under `pondie/tests/fixtures/examples/` are checked on every test run |
| [ars-crosswalk.md](ars-crosswalk.md) | Field-level comparison against CDISC's Analysis Results Standard — the closest peer this schema has, and so the main check on the model/contrast split. For design comparison, not an executable map |
| [standards-crosswalk.md](standards-crosswalk.md) | The same reading against BIDS Stats Models and NIDM-Results — what each represents, where they are more expressive, and where this schema keeps something they cannot say. Companion to the ARS crosswalk and does not repeat it |

# Ideation about LLM extraction workflow

| LLM entity identification | Emit |
|---|---|
| `Group` | `local_id`, `name` |
| `Task` | `local_id`, `name` |
| `Acquisition` | `local_id`, `name` |
| `Preprocessing` | `local_id`, `name` |
| `StatisticalModel` | `local_id`, `name` |
| `Assessment` | `local_id`, `name` |
| `Region` | `local_id`, `name` |
| `Predictor` | `local_id`, `name` |
| `Condition` | `local_id`, `name` |


independent parsing of tables.

| LLM table parsing | Emit |
|---|---|
| `Analysis` | the coordinates and name of the analysis |


## Notes

Tasks can have multiple acquisitions, from either
simultaneous recordings (EEG+fMRI) for a particular task,
or from multiple sites/or the scanner changing during data collection. I am not representing the difference on purpose.
