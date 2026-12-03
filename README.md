# SpecScribe

[中文](README.zh-CN.md)

SpecScribe turns one YAML API model into **OpenAPI 3.1**, **Swagger 2.0**, and
**Markdown** documentation. It is built for teams that already know their endpoints and
fields and want a repeatable, reviewable documentation pipeline.

## Features

- **One model, three outputs** — OpenAPI 3.1, Swagger 2.0, and Markdown from the same
  source.
- **Typed parameters** — string, integer, number, boolean, and arrays with item types.
- **Path validation** — path placeholders must match declared, required path parameters.
- **Pagination** — opt in per resource and generate `page`/`size` or `start`/`size`
  parameters.
- **CSV field import** — turn a table/column CSV into a starter model with camelCase,
  snake_case, or preserved names.
- **Custom templates** — render your own output with a Jinja2 template.
- **CLI and library** — use `specscribe` from the shell or import the generators.
- **No runtime server** — SpecScribe produces static documents; it does not proxy or
  serve your API.

## Quickstart

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -e ".[dev]"
specscribe init
specscribe validate -c api.yaml
specscribe generate -c api.yaml -f openapi3 -o openapi.json
specscribe generate -c api.yaml -f swagger2 -o swagger.json
specscribe generate -c api.yaml -f markdown -o api.md
```

`specscribe init` writes a generic example with order endpoints.

## API model

```yaml
info:
  title: Orders API
  version: 1.0.0
  description: Example API.

servers:
  - url: https://api.example.com
    description: Production

base_path: /api/v1

tags:
  - name: orders
    description: Order operations

resources:
  - name: list_orders
    path: /orders
    summary: List orders
    tag: orders
    parameters:
      - name: status
        location: query
        type: string
        required: false
        description: Filter by order status.
      - name: limit
        location: query
        type: integer
        default: 20
    responses:
      - status_code: 200
        description: OK
      - status_code: 400
        description: Bad request

  - name: get_order
    path: /orders/{order_id}
    summary: Get one order
    tag: orders
    parameters:
      - name: order_id
        location: path
        type: integer
        required: true
    responses:
      - status_code: 200
        description: OK
      - status_code: 404
        description: Not found
```

Rules:

- `base_path` and resource paths must start with `/`; the generated route is the join of
  both.
- Path parameters are automatically marked required.
- Resource names, paths, and methods must be unique.
- Resource and parameter names must be valid identifiers.
- v0.1 supports `GET` only, because the source APIs are read-only.

## Pagination

Declare pagination once and opt in per resource:

```yaml
pagination:
  style: page   # page or offset
  default_size: 20
  max_size: 200

resources:
  - name: list_orders
    path: /orders
    pagination: true
    parameters: []
```

- `style: page` adds `page` and `size` query parameters.
- `style: offset` adds `start` and `size` query parameters.
- Parameters already declared on the resource are kept, and the generator does not add a
  duplicate with the same name.

## Output formats

| Format | Command | Notes |
| --- | --- | --- |
| OpenAPI 3.1 | `-f openapi3` | Default; JSON or YAML based on the output suffix |
| Swagger 2.0 | `-f swagger2` | Uses `basePath`, `host`, and `schemes` from the model |
| Markdown | `-f markdown` | Endpoint and parameter tables |
| Custom | `-f template --template file.jinja2` | Jinja2 context includes `spec`, `spec_dict`, `openapi3`, `swagger2`, `markdown` |

JSON is written for `.json` output; YAML is written for `.yaml` and `.yml` output.

## CSV field import

```csv
resource,column,type,required,description
orders,order_id,integer,false,Order identifier
orders,customer_id,integer,false,Customer identifier
orders,status,string,false,Order status
```

```bash
specscribe fields -i examples/fields.csv -o api.yaml \
  --title "Orders API" --base-path /api/v1 --field-case camel
```

Generate a Markdown table directly:

```bash
specscribe fields -i examples/fields.csv --format markdown -o api.md \
  --title "Orders API"
```

Accepted headers:

- Resource: `resource`, `table`, or `topic`
- Column: `column`, `field`, or `column_name`
- Optional: `type` / `data_type`, `required` / `is_required`,
  `description` / `desc` / `comment`

Unknown types fall back to `string`. `--field-case` accepts `camel`, `snake`, or
`preserve`.

## Custom templates

```jinja2
# {{ spec.info.title }}

{% for resource in spec.resources %}
- {{ resource.method }} {{ resource.path }}
{% endfor %}
```

```bash
specscribe generate -c api.yaml -f template --template spec.md.jinja2 -o spec.md
```

Templates are trusted local files. Autoescaping is disabled because the output is
usually Markdown or JSON.

## CLI

```bash
specscribe init [-o api.yaml] [--force]
specscribe validate -c api.yaml
specscribe generate -c api.yaml -f openapi3 -o openapi.json
specscribe generate -c api.yaml -f swagger2 -o swagger.json
specscribe generate -c api.yaml -f markdown -o api.md
specscribe generate -c api.yaml -f template --template spec.jinja2 -o spec.md
specscribe fields -i fields.csv -o api.yaml --title "Orders API"
```

## FAQ

**Does SpecScribe serve my API?**
No. It only generates static documentation. Use it in CI to keep specs in sync with your
model.

**Why support Swagger 2.0?**
Many internal platforms still import Swagger 2.0. OpenAPI 3.1 is the default for new
integrations.

**Can it document POST or request bodies?**
Not in v0.1. The source APIs were read-only `GET` services; request bodies and other
methods can be added without changing the model shape.

**Does it include any company-specific tables or fields?**
No. The examples use generic orders and customers. The tool is a clean-room
implementation of the documentation workflow.

## Development

```bash
pytest
ruff check .
```

## License

Licensed under the [Apache License, Version 2.0](LICENSE).
