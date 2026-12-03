"""Import table fields from CSV and build a starter API model."""

from __future__ import annotations

import csv
import re
from pathlib import Path

import yaml
from pydantic import ValidationError

from .errors import FieldImportError
from .models import ApiSpec, Info, Parameter, Resource
from .naming import to_camel, to_snake

TRUE_VALUES = {"1", "true", "yes", "y", "required"}
RESOURCE_HEADERS = ("resource", "table", "topic")
COLUMN_HEADERS = ("column", "field", "column_name")
DESCRIPTION_HEADERS = ("description", "desc", "comment")
TYPE_MAP = {
    "int": "integer",
    "integer": "integer",
    "bigint": "integer",
    "smallint": "integer",
    "float": "number",
    "double": "number",
    "decimal": "number",
    "numeric": "number",
    "number": "number",
    "bool": "boolean",
    "boolean": "boolean",
    "string": "string",
    "text": "string",
    "varchar": "string",
    "char": "string",
    "date": "string",
    "datetime": "string",
    "timestamp": "string",
    "time": "string",
}
IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def import_fields(
    path: str | Path,
    *,
    field_case: str = "camel",
    title: str = "Generated API",
    version: str = "0.1.0",
    base_path: str = "/api/v1",
) -> ApiSpec:
    csv_path = Path(path)
    if not csv_path.is_file():
        raise FieldImportError(f"field CSV not found: {csv_path}")
    if field_case not in {"preserve", "camel", "snake"}:
        raise FieldImportError(f"unknown field case: {field_case}")

    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise FieldImportError("field CSV must have a header row")
            headers = {_normalize_header(name): name for name in reader.fieldnames}
            resource_key = _first_header(headers, RESOURCE_HEADERS)
            column_key = _first_header(headers, COLUMN_HEADERS)
            if resource_key is None or column_key is None:
                raise FieldImportError(
                    "field CSV must contain a resource/table column and a column/field column"
                )

            type_key = headers.get("type") or headers.get("data_type")
            required_key = headers.get("required") or headers.get("is_required")
            description_key = _first_header(headers, DESCRIPTION_HEADERS)

            resources: dict[str, list[Parameter]] = {}
            for row in reader:
                resource_raw = (row.get(resource_key) or "").strip()
                column_raw = (row.get(column_key) or "").strip()
                if not resource_raw or not column_raw:
                    continue

                resource_name = _resource_name(resource_raw)
                description = (
                    (row.get(description_key) or "").strip() if description_key else ""
                )
                parameter = Parameter(
                    name=_parameter_name(column_raw, field_case),
                    location="query",
                    type=_type_name(row.get(type_key) if type_key else None),
                    required=_is_required(row.get(required_key) if required_key else None),
                    description=description or None,
                )
                resources.setdefault(resource_name, []).append(parameter)
    except (OSError, csv.Error) as exc:
        raise FieldImportError(f"cannot read field CSV: {exc}") from exc

    if not resources:
        raise FieldImportError("field CSV did not contain any usable rows")

    for name, parameters in resources.items():
        names = [parameter.name for parameter in parameters]
        if len(names) != len(set(names)):
            raise FieldImportError(f"resource '{name}' has duplicate parameter names")

    try:
        return ApiSpec(
            info=Info(
                title=title,
                version=version,
                description="Generated from a field CSV.",
            ),
            base_path=base_path,
            resources=[
                Resource(
                    name=name,
                    path=f"/{name}",
                    summary=f"{name} records",
                    parameters=parameters,
                )
                for name, parameters in resources.items()
            ],
        )
    except ValidationError as exc:
        raise FieldImportError(str(exc)) from exc


def spec_to_yaml(spec: ApiSpec) -> str:
    return yaml.safe_dump(
        spec.model_dump(exclude_none=True),
        sort_keys=False,
        allow_unicode=True,
    )


def _normalize_header(value: str) -> str:
    return value.strip().lower().replace(" ", "_")


def _first_header(headers: dict[str, str], candidates: tuple[str, ...]) -> str | None:
    for candidate in candidates:
        if candidate in headers:
            return headers[candidate]
    return None


def _resource_name(raw: str) -> str:
    name = to_snake(raw.strip())
    name = re.sub(r"[^a-z0-9_]+", "_", name).strip("_")
    if not name:
        raise FieldImportError(f"invalid resource name: {raw}")
    if not re.match(r"^[A-Za-z_]", name):
        name = f"r_{name}"
    return name


def _parameter_name(raw: str, field_case: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", raw.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned:
        raise FieldImportError(f"invalid column name: {raw}")

    if field_case == "camel":
        name = to_camel(cleaned)
    elif field_case == "snake":
        name = to_snake(cleaned)
    else:
        name = cleaned

    if name and name[0].isdigit():
        name = f"f_{name}"
    if not IDENTIFIER_RE.match(name):
        raise FieldImportError(f"invalid parameter name: {raw}")
    return name


def _type_name(raw: str | None) -> str:
    return TYPE_MAP.get((raw or "string").strip().lower(), "string")


def _is_required(raw: str | None) -> bool:
    return (raw or "").strip().lower() in TRUE_VALUES
