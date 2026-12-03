"""Shared helpers for generators."""

from __future__ import annotations

from .models import ApiSpec, Parameter, Resource, Tag


def effective_parameters(spec: ApiSpec, resource: Resource) -> list[Parameter]:
    parameters = list(resource.parameters)
    if not spec.pagination or not resource.pagination:
        return parameters

    existing = {parameter.name for parameter in parameters}
    config = spec.pagination

    if config.style == "page":
        if "page" not in existing:
            parameters.append(
                Parameter(
                    name="page",
                    location="query",
                    type="integer",
                    default=1,
                    minimum=1,
                    description="Page number, starting at 1.",
                )
            )
    else:
        if "start" not in existing:
            parameters.append(
                Parameter(
                    name="start",
                    location="query",
                    type="integer",
                    default=0,
                    minimum=0,
                    description="Offset of the first row, starting at 0.",
                )
            )

    if "size" not in existing:
        parameters.append(
            Parameter(
                name="size",
                location="query",
                type="integer",
                default=config.default_size,
                minimum=1,
                maximum=config.max_size,
                description=f"Page size (max {config.max_size}).",
            )
        )

    return parameters


def collect_tags(spec: ApiSpec) -> list[dict[str, str]]:
    tags: dict[str, Tag] = {tag.name: tag for tag in spec.tags}
    for resource in spec.resources:
        if resource.tag and resource.tag not in tags:
            tags[resource.tag] = Tag(name=resource.tag)
    return [
        {"name": tag.name, **({"description": tag.description} if tag.description else {})}
        for tag in tags.values()
    ]


def parameter_schema(parameter: Parameter) -> dict:
    schema: dict = {"type": parameter.type}
    if parameter.type == "array":
        schema["items"] = {"type": parameter.items_type}
    if parameter.enum:
        schema["enum"] = list(parameter.enum)
    if parameter.default is not None:
        schema["default"] = parameter.default
    if parameter.minimum is not None:
        schema["minimum"] = parameter.minimum
    if parameter.maximum is not None:
        schema["maximum"] = parameter.maximum
    return schema
