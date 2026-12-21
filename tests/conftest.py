from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
STUDY = "x7Ex4mpleA01"


@pytest.fixture
def example_paths() -> dict[str, Path]:
    paper = EXAMPLES / "corpus" / STUDY
    return {
        "bundle": paper,
        "parsed_paper": paper / "parse" / "parsed_paper.json",
        "coordinate_parse": paper / "parse" / "coordinate_parse.json",
        "record": EXAMPLES / "run" / "records" / f"{STUDY}.extraction.json",
        "revision": EXAMPLES / "run" / "revisions" / f"{STUDY}.coordinate_parse.json",
    }


@pytest.fixture
def generator():
    path = ROOT / "tools" / "generate_models.py"
    spec = importlib.util.spec_from_file_location("generate_models", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["generate_models"] = module
    spec.loader.exec_module(module)
    return module


def annotated_document(tmp_path: Path, yaml_text: str, top_class: str):
    """The JSON Schema for `top_class` from a tiny LinkML schema, with its SchemaView."""
    from linkml.generators.jsonschemagen import JsonSchemaGenerator
    from linkml_runtime.utils.schemaview import SchemaView

    path = tmp_path / "tiny.yaml"
    path.write_text(yaml_text, "utf-8")
    view = SchemaView(str(path))
    view.merge_imports()
    document = json.loads(JsonSchemaGenerator(view.schema, top_class=top_class).serialize())
    return document, view


def load(path: Path) -> dict:
    return json.loads(path.read_text("utf-8"))


#: The record's definition lists, which it must state even when empty.
ROOT_LISTS = (
    "groups", "tasks", "assessments", "regions", "devices", "acquisitions",
    "preprocessings", "model_estimations", "inference_settings", "measures",
)


def minimal_record(**fields) -> dict:
    """The smallest valid study record, with `fields` set on its root."""
    record = {
        "extraction_metadata": {"extractor_model": "example-model", "extractor_version": "0"},
        "local_id": STUDY,
        **{name: [] for name in ROOT_LISTS},
    }
    record.update(fields)
    return record


@pytest.fixture(scope="session")
def record_view():
    """The study record schema through LinkML's SchemaView."""
    schema_view = pytest.importorskip(
        "linkml_runtime.utils.schemaview", reason="schema checks need the `generate` extra"
    )
    from study_schema import linkml

    # Imports are not merged, so each element keeps the module it came from.
    return schema_view.SchemaView(str(linkml.RECORD))


@pytest.fixture(scope="session")
def record_classes(record_view):
    """The record's own classes, name -> ClassDefinition, without the evidence add-on's."""
    return {
        name: cls
        for name, cls in record_view.all_classes().items()
        if record_view.in_schema(name) != "extraction-evidence"
    }
