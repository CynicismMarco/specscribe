"""Swagger 2.0 generator."""

from __future__ import annotations

from urllib.parse import urlparse

from .common import collect_tags, effective_parameters
from .errors import GenerationError
from .models import ApiSpec, Parameter, Response


def build_swagger2(spec: ApiSpec) -> dict:
    document: dict = {
        "swagger": "2.0",
        "info": _info(spec),
        "paths": {},
    }

    if spec.base_path:
        document["basePath"] = spec.base_path

    if spec.servers:
        parsed = urlparse(spec.servers[0].url)
        if parsed.netloc:
            document["host"] = parsed.netloc
        if parsed.scheme in {"http", "https"}:
            document["schemes"] = [parsed.scheme]

    tags = collect_tags(spec)
    if tags:
        document["tags"] = tags

    for resource in spec.resources:
        operation: dict = {
            "operationId": resource.operation_id or resource.name,
            "summary": resource.summary or resource.name,
            "produces": ["application/json"],
            "parameters": [
                _parameter(parameter) for parameter in effective_parameters(spec, resource)
            ],
            "responses": {
                str(response.status_code): _response(response)
                for response in resource.responses
            },
        }
        if resource.description:
            operation["description"] = resource.description
        if resource.tag:
            operation["tags"] = [resource.tag]

        document["paths"].setdefault(resource.path, {})[resource.method.lower()] = operation

    return document


def _info(spec: ApiSpec) -> dict:
    info: dict = {"title": spec.info.title, "version": spec.info.version}
    if spec.info.description:
        info["description"] = spec.info.description
    if spec.info.contact:
        info["contact"] = spec.info.contact.model_dump(exclude_none=True)
    if spec.info.license:
        info["license"] = spec.info.license.model_dump(exclude_none=True)
    return info


def _parameter(parameter: Parameter) -> dict:
    if parameter.location == "cookie":
        raise GenerationError("Swagger 2.0 does not support cookie parameters")

    data: dict = {
        "name": parameter.name,
        "in": parameter.location,
        "required": parameter.required,
        "type": parameter.type,
    }
    if parameter.type == "array":
        data["items"] = {"type": parameter.items_type}
    if parameter.enum:
        data["enum"] = list(parameter.enum)
    if parameter.default is not None:
        data["default"] = parameter.default
    if parameter.minimum is not None:
        data["minimum"] = parameter.minimum
    if parameter.maximum is not None:
        data["maximum"] = parameter.maximum
    if parameter.description:
        data["description"] = parameter.description
    return data


def _response(response: Response) -> dict:
    return {"description": response.description}
