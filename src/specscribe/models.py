"""Validated data model for an API specification."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
PATH_PARAM_RE = re.compile(r"\{([^{}]+)\}")


class Contact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    email: str | None = None
    url: str | None = None


class LicenseInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    url: str | None = None


class Info(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    version: str = Field(min_length=1)
    description: str | None = None
    contact: Contact | None = None
    license: LicenseInfo | None = None


class Server(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str = Field(min_length=1)
    description: str | None = None


class Tag(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    description: str | None = None


class Pagination(BaseModel):
    model_config = ConfigDict(extra="forbid")

    style: Literal["page", "offset"] = "page"
    default_size: int = Field(default=20, ge=1, le=1000)
    max_size: int = Field(default=200, ge=1, le=5000)

    @model_validator(mode="after")
    def _check_sizes(self) -> Pagination:
        if self.default_size > self.max_size:
            raise ValueError("default_size must be less than or equal to max_size")
        return self


class Parameter(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    location: Literal["query", "path", "header", "cookie"] = "query"
    type: Literal["string", "integer", "number", "boolean", "array"] = "string"
    required: bool = False
    description: str | None = None
    enum: list[str] | None = None
    default: Any | None = None
    minimum: float | None = None
    maximum: float | None = None
    items_type: Literal["string", "integer", "number", "boolean"] | None = None

    @field_validator("name")
    @classmethod
    def _check_name(cls, value: str) -> str:
        if not IDENTIFIER_RE.match(value):
            raise ValueError(f"invalid parameter name: {value}")
        return value

    @model_validator(mode="after")
    def _check_shape(self) -> Parameter:
        if self.type == "array" and self.items_type is None:
            raise ValueError("items_type is required for array parameters")
        if self.type != "array" and self.items_type is not None:
            raise ValueError("items_type is only valid for array parameters")
        if self.location == "path" and not self.required:
            self.required = True
        if (
            self.minimum is not None
            and self.maximum is not None
            and self.minimum > self.maximum
        ):
            raise ValueError("minimum must be less than or equal to maximum")
        if (
            self.minimum is not None or self.maximum is not None
        ) and self.type not in {"integer", "number"}:
            raise ValueError(
                "minimum and maximum are only valid for integer or number parameters"
            )
        if self.enum is not None and not self.enum:
            raise ValueError("enum cannot be an empty list")
        return self


class Response(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status_code: int = Field(ge=100, le=599)
    description: str = "OK"
    content_type: str = "application/json"


class Resource(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    path: str
    method: Literal["GET"] = "GET"
    summary: str | None = None
    description: str | None = None
    tag: str | None = None
    operation_id: str | None = None
    pagination: bool = False
    parameters: list[Parameter] = Field(default_factory=list)
    responses: list[Response] = Field(
        default_factory=lambda: [
            Response(status_code=200, description="OK"),
            Response(status_code=400, description="Bad request"),
            Response(status_code=500, description="Internal server error"),
        ]
    )

    @field_validator("name")
    @classmethod
    def _check_name(cls, value: str) -> str:
        if not IDENTIFIER_RE.match(value):
            raise ValueError(f"invalid resource name: {value}")
        return value

    @field_validator("path")
    @classmethod
    def _check_path(cls, value: str) -> str:
        if not value.startswith("/"):
            raise ValueError("resource path must start with '/'")
        return value

    @model_validator(mode="after")
    def _check_parameters(self) -> Resource:
        parameter_names = [parameter.name for parameter in self.parameters]
        if len(parameter_names) != len(set(parameter_names)):
            raise ValueError(f"resource '{self.name}': duplicate parameter names")

        status_codes = [response.status_code for response in self.responses]
        if len(status_codes) != len(set(status_codes)):
            raise ValueError(f"resource '{self.name}': duplicate response status codes")

        placeholders = set(PATH_PARAM_RE.findall(self.path))
        path_parameters = {
            parameter.name for parameter in self.parameters if parameter.location == "path"
        }
        if placeholders != path_parameters:
            missing = sorted(placeholders - path_parameters)
            extra = sorted(path_parameters - placeholders)
            details = []
            if missing:
                details.append("missing path parameters: " + ", ".join(missing))
            if extra:
                details.append("path parameters not in path: " + ", ".join(extra))
            raise ValueError(f"resource '{self.name}': " + "; ".join(details))
        return self


class ApiSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    info: Info
    servers: list[Server] = Field(default_factory=list)
    base_path: str = ""
    tags: list[Tag] = Field(default_factory=list)
    pagination: Pagination | None = None
    resources: list[Resource]

    @field_validator("base_path")
    @classmethod
    def _check_base_path(cls, value: str) -> str:
        if value and not value.startswith("/"):
            raise ValueError("base_path must be empty or start with '/'")
        return value.rstrip("/")

    @model_validator(mode="after")
    def _check_resources(self) -> ApiSpec:
        if not self.resources:
            raise ValueError("at least one resource is required")

        names = [resource.name for resource in self.resources]
        if len(names) != len(set(names)):
            raise ValueError("resource names must be unique")

        routes = [
            (resource.method, join_paths(self.base_path, resource.path))
            for resource in self.resources
        ]
        if len(routes) != len(set(routes)):
            raise ValueError("resource method and path combinations must be unique")

        operation_ids = [
            resource.operation_id or resource.name for resource in self.resources
        ]
        if len(operation_ids) != len(set(operation_ids)):
            raise ValueError("operation ids must be unique")
        return self


def join_paths(base_path: str, path: str) -> str:
    if not base_path:
        return path
    return base_path.rstrip("/") + "/" + path.lstrip("/")
