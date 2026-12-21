"""The contracts as JSON Schema, generated alongside the models.

    from study_schema.jsonschema import load
    load("coordinate-parse")   # -> dict
    value_children("study-record", "Modality")["MRI"]   # -> ("fMRI", "sMRI", "dMRI", "MRS")
    unanswered(record)   # -> ["analyses[2].prespecification", ...]

Names: parsed-paper, coordinate-parse, study-record.
"""

from __future__ import annotations

import json
from importlib import resources
from typing import Any, NamedTuple

NAMES = ("parsed-paper", "coordinate-parse", "study-record")


def load(name: str) -> dict[str, Any]:
    """The JSON Schema for one contract."""
    if name not in NAMES:
        raise KeyError(f"no JSON Schema named {name!r}; one of {', '.join(NAMES)}")
    text = resources.files(__name__).joinpath(f"{name}.schema.json").read_text("utf-8")
    return json.loads(text)


class Reference(NamedTuple):
    """A property holding another entity's local_id, with the class and slot it sits on.

    `multivalued` is true when the property is an array of identifiers rather than one.
    """

    cls: str
    slot: str
    target: str
    multivalued: bool


def references(name: str) -> list[Reference]:
    """The reference properties of one contract, sorted by class and slot."""
    rows = [
        Reference(cls, slot, prop["x-reference"], "items" in prop)
        for cls, definition in load(name)["$defs"].items()
        for slot, prop in definition.get("properties", {}).items()
        if "x-reference" in prop
    ]
    return sorted(rows, key=lambda row: (row.cls, row.slot))


def unique_keys(name: str) -> dict[str, tuple[tuple[str, ...], ...]]:
    """The unique keys of each class that declares one, sorted by class; keys are tuples."""
    return dict(
        sorted(
            (cls, tuple(tuple(key) for key in definition["x-unique-keys"]))
            for cls, definition in load(name)["$defs"].items()
            if "x-unique-keys" in definition
        )
    )


def recommended(name: str) -> dict[str, tuple[str, ...]]:
    """The recommended slots of each class that has any, sorted by class.

    A recommended slot holds a fact the source may not state. A record answers it either
    with a value or with an evidence entry for its path stating
    `extraction_status: not_reported`; `unanswered` lists the ones it does neither for.
    """
    return dict(
        sorted(
            (cls, tuple(definition["x-recommended"]))
            for cls, definition in load(name)["$defs"].items()
            if "x-recommended" in definition
        )
    )


def _class_of(node: dict, candidates: list[str]) -> str | None:
    """Which of a polymorphic slot's classes `node` is: the one its designator names."""
    if len(candidates) == 1:
        return candidates[0]
    named = [cls for cls in candidates if cls in node.values()]
    return named[0] if len(named) == 1 else None


def _classes(prop: dict[str, Any]) -> list[str]:
    """The classes a property's objects can be, from its `$ref` or `anyOf` of refs."""
    prop = prop.get("items", prop)
    refs = [prop] if "$ref" in prop else prop.get("anyOf", [])
    return [ref["$ref"].rsplit("/", 1)[-1] for ref in refs if "$ref" in ref]


def unanswered(record: Any) -> list[str]:
    """The paths of recommended slots a study record neither fills nor states `not_reported`.

    `record` is a study-record document, or a `models.record.Study`. A slot is filled when
    it holds anything but `null` or `[]`. Paths follow the evidence grammar,
    `analyses[0].prespecification`, in document order.
    """
    if hasattr(record, "model_dump"):
        record = record.model_dump(mode="json")
    document = load("study-record")
    definitions = document["$defs"]
    stated = {
        entry["path"]
        for entry in record.get("evidence") or []
        if entry.get("extraction_status") == "not_reported"
    }
    missing: list[str] = []

    def visit(node: dict, cls: str, path: str) -> None:
        definition = definitions[cls]
        for slot in definition.get("x-recommended", ()):
            here = f"{path}.{slot}" if path else slot
            if node.get(slot) in (None, []) and here not in stated:
                missing.append(here)
        for slot, prop in definition.get("properties", {}).items():
            value = node.get(slot)
            candidates = _classes(prop)
            if not candidates or value is None:
                continue
            here = f"{path}.{slot}" if path else slot
            items = enumerate(value) if isinstance(value, list) else [(None, value)]
            for index, item in items:
                child = _class_of(item, candidates) if isinstance(item, dict) else None
                if child:
                    visit(item, child, here if index is None else f"{here}[{index}]")

    visit(record, "Study", "")
    return missing


def value_parents(name: str, enum: str) -> dict[str, str]:
    """Each value of one enum that refines a coarser value (its LinkML `is_a`), mapped to
    that value, in declared order. KeyError for an enum the contract does not have."""
    definition = load(name)["$defs"][enum]
    parents = definition.get("x-parents", {})
    return {value: parents[value] for value in definition["enum"] if value in parents}


def value_children(name: str, enum: str) -> dict[str, tuple[str, ...]]:
    """Each value of one enum that other values refine, mapped to them in declared order."""
    children: dict[str, list[str]] = {}
    for value, parent in value_parents(name, enum).items():
        children.setdefault(parent, []).append(value)
    return {parent: tuple(values) for parent, values in children.items()}


__all__ = [
    "NAMES",
    "Reference",
    "load",
    "recommended",
    "references",
    "unanswered",
    "unique_keys",
    "value_children",
    "value_parents",
]
