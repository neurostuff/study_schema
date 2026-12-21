"""The LinkML schemas the package is generated from, as paths into the installed package.

    RECORD         neuroimaging-study.yaml          the study record: pondie -> pipeline -> neurostore
    EVIDENCE       evidence.yaml                    the evidence sidecar RECORD imports
    PAPER_PARSE    neuroimaging-paper-parse.yaml    ingestion -> pondie, ingester
"""

from pathlib import Path

_DIRECTORY = Path(__file__).parent

RECORD = _DIRECTORY / "neuroimaging-study.yaml"
EVIDENCE = _DIRECTORY / "evidence.yaml"
PAPER_PARSE = _DIRECTORY / "neuroimaging-paper-parse.yaml"
