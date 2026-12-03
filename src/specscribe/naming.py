"""Field naming helpers."""

from __future__ import annotations

import re

CAMEL_BOUNDARY_RE = re.compile(r"([a-z0-9])([A-Z])")


def to_camel(name: str) -> str:
    if "_" not in name:
        return name
    parts = [part for part in name.split("_") if part]
    if not parts:
        return name
    head, *tail = parts
    return head + "".join(part[:1].upper() + part[1:].lower() for part in tail)


def to_snake(name: str) -> str:
    if "_" in name and name.lower() == name:
        return name
    return CAMEL_BOUNDARY_RE.sub(r"\1_\2", name).lower()
