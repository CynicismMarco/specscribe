"""OpenAPI 3.1 generator."""

from __future__ import annotations

from .common import collect_tags, effective_parameters, parameter_schema
from .models import ApiSpec, Parameter, Response, join_paths


def build_openapi3(spec: ApiSpec) -> dict:
    document: dict = {
        "openapi": "3.1.0",
        "info": _info(spec),
        "paths": {},
    }

    servers = [
        {"url": server.url, **({"description": server.description} if server.description else {})}
        for server in spec.servers
    ]
    if servers:
        document["servers"] = servers

    tags = collect_tags(spec)
    if tags:
        document["tags"] = tags

    for resource in spec.resources:
        path = join_paths(spec.base_path, resource.path)
        operation: dict = {
            "operationId": resource.operation_id or resource.name,
            "summary": resource.summary or resource.name,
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

        document["paths"].setdefault(path, {})[resource.method.lower()] = operation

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
    data = {
        "name": parameter.name,
        "in": parameter.location,
        "required": parameter.required,
        "schema": parameter_schema(parameter),
    }
    if parameter.description:
        data["description"] = parameter.description
    return data


def _response(response: Response) -> dict:
    data: dict = {"description": response.description}
    if 200 <= response.status_code < 300:
        data["content"] = {response.content_type: {"schema": {"type": "object"}}}
    return data
