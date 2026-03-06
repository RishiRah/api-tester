from pathlib import Path
from typing import Any, Dict

import yaml
from pydantic import ValidationError

from .exceptions import LoadError
from .models import TestSuite


def load_suite(path: str | Path, cli_vars: Dict[str, Any] | None = None) -> TestSuite:
    """Parse a YAML file and return a validated TestSuite."""
    p = Path(path)
    if not p.exists():
        raise LoadError(f"File not found: {path}")
    try:
        raw = yaml.safe_load(p.read_text())
    except yaml.YAMLError as exc:
        raise LoadError(f"YAML parse error in {path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise LoadError(f"Expected a YAML mapping at top level in {path}")

    # Merge CLI variable overrides into suite variables
    if cli_vars:
        raw.setdefault("variables", {})
        raw["variables"].update(cli_vars)

    try:
        return TestSuite.model_validate(raw)
    except ValidationError as exc:
        raise LoadError(f"Schema validation failed in {path}:\n{exc}") from exc
