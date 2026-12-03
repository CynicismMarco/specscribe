# SpecScribe

[English](README.md) | 中文

用一份 YAML API 模型，同时生成 **OpenAPI 3.1**、**Swagger 2.0** 和 **Markdown** 文档。面向已经明确接口和字段、希望把文档生成做成可重复流程的团队。

## 特性

- **一份模型，三种输出**：OpenAPI 3.1、Swagger 2.0、Markdown。
- **类型化参数**：string、integer、number、boolean，以及带元素类型的 array。
- **路径校验**：路径占位符必须与声明的 path 参数一致，path 参数自动标记为必填。
- **分页**：在资源上按需开启，自动生成 `page`/`size` 或 `start`/`size` 参数。
- **CSV 字段导入**：把 table/column CSV 转成初始模型，支持 camel、snake 或保留原命名。
- **自定义模板**：用 Jinja2 渲染自己的输出格式。
- **CLI + 库**：命令行使用，也可以直接导入生成器。
- **不启动服务**：只生成静态文档，不代理、不托管 API。

## 快速开始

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

`specscribe init` 会生成一个订单接口的通用示例。

## API 模型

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

规则：

- `base_path` 和资源路径必须以 `/` 开头，最终路由是两者的拼接。
- path 参数会自动标记为必填。
- 资源名、路径、方法组合必须唯一。
- 资源名和参数名必须是合法标识符。
- v0.1 只支持 `GET`，因为来源接口都是只读接口。

## 分页

在顶层声明一次，在资源上按需开启：

```yaml
pagination:
  style: page   # page 或 offset
  default_size: 20
  max_size: 200

resources:
  - name: list_orders
    path: /orders
    pagination: true
    parameters: []
```

- `style: page` 自动添加 `page` 和 `size` 查询参数。
- `style: offset` 自动添加 `start` 和 `size` 查询参数。
- 资源上已声明的参数会保留，生成器不会重复添加同名参数。

## 输出格式

| 格式 | 命令 | 说明 |
| --- | --- | --- |
| OpenAPI 3.1 | `-f openapi3` | 默认；根据输出后缀写 JSON 或 YAML |
| Swagger 2.0 | `-f swagger2` | 使用模型中的 `basePath`、`host`、`schemes` |
| Markdown | `-f markdown` | 接口和参数表格 |
| 自定义 | `-f template --template file.jinja2` | Jinja2 上下文含 `spec`、`spec_dict`、`openapi3`、`swagger2`、`markdown` |

输出 `.json` 写 JSON，输出 `.yaml` 或 `.yml` 写 YAML。

## CSV 字段导入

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

也可以直接生成 Markdown 表格：

```bash
specscribe fields -i examples/fields.csv --format markdown -o api.md \
  --title "Orders API"
```

支持的列名：

- 资源：`resource`、`table`、`topic`
- 字段：`column`、`field`、`column_name`
- 可选：`type` / `data_type`、`required` / `is_required`、
  `description` / `desc` / `comment`

未知类型按 `string` 处理。`--field-case` 支持 `camel`、`snake`、`preserve`。

## 自定义模板

```jinja2
# {{ spec.info.title }}

{% for resource in spec.resources %}
- {{ resource.method }} {{ resource.path }}
{% endfor %}
```

```bash
specscribe generate -c api.yaml -f template --template spec.md.jinja2 -o spec.md
```

模板是本地可信文件，输出通常是 Markdown 或 JSON，因此关闭了自动转义。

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

## 常见问题

**SpecScribe 会启动 API 服务吗？**
不会。它只生成静态文档，可以在 CI 里运行，保持模型和文档同步。

**为什么还支持 Swagger 2.0？**
不少内部平台仍然只导入 Swagger 2.0；新接入默认用 OpenAPI 3.1。

**能文档化 POST 或请求体吗？**
v0.1 还不支持。来源接口都是只读 `GET`，后续可以在不改模型结构的前提下扩展。

**会带公司内部表或字段吗？**
不会。示例只用通用的 orders/customers，工具本身是净室实现。

## 开发

```bash
pytest
ruff check .
```

## 协议

本项目采用 [Apache License 2.0](LICENSE) 许可。
