"""Synthetic-only data gate.

Cases load only from data/synthetic/ and only if they declare `"synthetic": true`.
Both checks are cheap, and together they make "accidentally ran on real data" a loud
failure instead of a silent one.
"""

import json
from pathlib import Path

from priorauth.domain import Case

SYNTHETIC_ROOT = Path(__file__).resolve().parents[2] / "data" / "synthetic"


class NonSyntheticDataError(ValueError):
    pass


def load_case(path: Path, root: Path = SYNTHETIC_ROOT) -> Case:
    resolved = path.resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise NonSyntheticDataError(f"{path} is outside {root}; only synthetic data may be loaded")
    raw = json.loads(resolved.read_text())
    if raw.get("synthetic") is not True:
        raise NonSyntheticDataError(f"{path} does not declare synthetic: true")
    return Case.model_validate(raw)
