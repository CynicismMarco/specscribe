"""Markdown documentation generator."""

from __future__ import annotations

from .common import effective_parameters
from .models import ApiSpec, Parameter, join_paths


def build_markdown(spec: ApiSpec) -> str:
    lines: list[str] = [f"# {spec.info.title}", ""]

    if spec.info.description:
        lines.extend([spec.info.description, ""])

    lines.extend([f"**Version:** {spec.info.version}", ""])

    if spec.servers:
        lines.extend(["## Servers", ""])
        for server in spec.servers:
            suffix = f" — {server.description}" if server.description else ""
            lines.append(f"- `{server.url}`{suffix}")
        lines.append("")

    lines.extend(["## Endpoints", ""])

    for resource in spec.resources:
        path = join_paths(spec.base_path, resource.path)
        lines.extend([f"### `{resource.method} {path}`", ""])

        if resource.summary:
            lines.extend([resource.summary, ""])
        if resource.description:
            lines.extend([resource.description, ""])
        if resource.tag:
            lines.extend([f"Tag: `{resource.tag}`", ""])

        parameters = effective_parameters(spec, resource)
        if parameters:
            lines.extend(
                [
                    "| Parameter | In | Type | Required | Description |",
                    "| --- | --- | --- | --- | --- |",
                ]
            )
            for parameter in parameters:
                lines.append(
                    "| {name} | {location} | {type} | {required} | {description} |".format(
                        name=_escape(parameter.name),
                        location=parameter.location,
                        type=_type_label(parameter),
                        required="yes" if parameter.required else "no",
                        description=_escape(parameter.description or ""),
                    )
                )
            lines.append("")
        else:
            lines.extend(["No parameters.", ""])

        if resource.responses:
            lines.extend(["| Status | Description |", "| --- | --- |"])
            for response in resource.responses:
                lines.append(
                    f"| {response.status_code} | {_escape(response.description)} |"
                )
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _type_label(parameter: Parameter) -> str:
    if parameter.type == "array":
        return f"array<{parameter.items_type}>"
    return parameter.type


def _escape(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")
