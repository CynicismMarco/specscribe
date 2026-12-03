"""Load and validate an API model from YAML or JSON."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from .errors import ConfigError
from .models import ApiSpec


def load_spec(path: str | Path) -> ApiSpec:
    spec_path = Path(path)
    if not spec_path.is_file():
        raise ConfigError(f"spec file not found: {spec_path}")

    try:
        raw = yaml.safe_load(spec_path.read_text(encoding="utf-8-sig")) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(f"invalid YAML in {spec_path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigError("top-level specification must be a mapping")

    try:
        return ApiSpec.model_validate(raw)
    except ValidationError as exc:
        raise ConfigError(str(exc)) from exc
