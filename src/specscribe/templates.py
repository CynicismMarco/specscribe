"""Render an API model with a user-provided Jinja2 template."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, TemplateError

from .errors import GenerationError
from .markdown import build_markdown
from .models import ApiSpec
from .openapi3 import build_openapi3
from .swagger2 import build_swagger2


def render_template(spec: ApiSpec, template_path: str | Path) -> str:
    path = Path(template_path)
    if not path.is_file():
        raise GenerationError(f"template not found: {path}")

    environment = Environment(
        loader=FileSystemLoader(str(path.parent)),
        autoescape=False,
        keep_trailing_newline=True,
    )
    try:
        template = environment.get_template(path.name)
        return template.render(
            spec=spec,
            spec_dict=spec.model_dump(),
            openapi3=build_openapi3(spec),
            swagger2=build_swagger2(spec),
            markdown=build_markdown(spec),
        )
    except TemplateError as exc:
        raise GenerationError(f"template error: {exc}") from exc
