"""Assemble the documentation site sources into `build/docs/` for mkdocs.

The reference pages are generated from the LinkML schemas with `gen-doc`, and every markdown
page under `docs/` is staged at the same path under `build/docs/` (the README becomes
`index.md`), so nothing here is committed:

    python tools/build_docs.py
    mkdocs build --strict

The guides link to each other, to the schema directories and to files that are not part of
the site. Their links are rewritten while staging so the markdown on disk keeps working on
GitHub: a link to another staged page is re-expressed from the page's staged location, schema
directories point at the reference and other repository files at GitHub. A link to a file
that does not exist is left alone, so `mkdocs build --strict` fails on it.
"""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from linkml.generators.docgen import DocGenerator

from study_schema import linkml

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "docs"
BLOB = "https://github.com/neurostuff/study_schema/blob/main/"
TREE = "https://github.com/neurostuff/study_schema/tree/main/"

#: Top-level schemas; the evidence sidecar is imported by the record and documented with it.
SCHEMAS = (linkml.RECORD, linkml.PAPER_PARSE)

DOCS = ROOT / "docs"


def staged_pages() -> dict[str, str]:
    """Each page's repository path, mapped to its path in the site."""
    pages = {"README.md": "index.md"}
    for path in sorted(DOCS.rglob("*.md")):
        pages[path.relative_to(ROOT).as_posix()] = path.relative_to(DOCS).as_posix()
    return pages


LINK = re.compile(r"\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\(([^)\s#]*)(#[^)\s]*)?\)")


def rewrite_links(markdown: str, source: Path, staged: dict[str, str]) -> str:
    here = os.path.dirname(staged[source.relative_to(ROOT).as_posix()])

    def replace(match: re.Match) -> str:
        text, target, anchor = match.group(1), match.group(2), match.group(3) or ""
        if not target or re.match(r"[a-z]+:", target):
            return match.group(0)
        path = (source.parent / target).resolve()
        try:
            relative = path.relative_to(ROOT).as_posix()
        except ValueError:
            relative = None
        if relative in staged:
            return f"[{text}]({os.path.relpath(staged[relative], here or '.')}{anchor})"
        if relative and relative.startswith("src/study_schema/linkml/") and path.is_dir():
            reference = os.path.relpath(f"reference/{path.name}/index.md", here or ".")
            return f"[{text}]({reference}{anchor})"
        if relative and path.exists():
            return f"[{text}]({TREE if path.is_dir() else BLOB}{relative})"
        return match.group(0)

    return LINK.sub(replace, markdown)


def main() -> None:
    if BUILD.parent.exists():
        shutil.rmtree(BUILD.parent)
    BUILD.mkdir(parents=True)

    for schema in SCHEMAS:
        DocGenerator(str(schema), mergeimports=True).serialize(
            directory=str(BUILD / "reference" / schema.stem)
        )

    pages = staged_pages()
    for name, target in pages.items():
        text = rewrite_links((ROOT / name).read_text(), ROOT / name, pages)
        (BUILD / target).parent.mkdir(parents=True, exist_ok=True)
        (BUILD / target).write_text(text)


if __name__ == "__main__":
    main()
