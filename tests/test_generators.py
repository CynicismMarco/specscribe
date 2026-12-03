import pytest

from specscribe.errors import GenerationError
from specscribe.markdown import build_markdown
from specscribe.models import ApiSpec, Parameter
from specscribe.openapi3 import build_openapi3
from specscribe.swagger2 import build_swagger2


@pytest.fixture()
def spec():
    return ApiSpec.model_validate(
        {
            "info": {
                "title": "Orders API",
                "version": "1.0.0",
                "description": "Example API.",
            },
            "servers": [{"url": "https://api.example.com", "description": "Prod"}],
            "base_path": "/api/v1",
            "tags": [{"name": "orders", "description": "Order operations"}],
            "pagination": {
                "style": "page",
                "default_size": 20,
                "max_size": 200,
            },
            "resources": [
                {
                    "name": "list_orders",
                    "path": "/orders",
                    "summary": "List orders",
                    "tag": "orders",
                    "pagination": True,
                    "parameters": [
                        {"name": "status", "location": "query", "type": "string"},
                        {
                            "name": "limit",
                            "location": "query",
                            "type": "integer",
                            "default": 20,
                        },
                    ],
                    "responses": [
                        {"status_code": 200, "description": "OK"},
                        {"status_code": 400, "description": "Bad request"},
                    ],
                },
                {
                    "name": "get_order",
                    "path": "/orders/{order_id}",
                    "tag": "orders",
                    "parameters": [
                        {
                            "name": "order_id",
                            "location": "path",
                            "type": "integer",
                        }
                    ],
                },
            ],
        }
    )


def test_openapi3_structure(spec):
    document = build_openapi3(spec)
    assert document["openapi"] == "3.1.0"
    assert document["info"]["title"] == "Orders API"
    assert document["servers"][0]["url"] == "https://api.example.com"
    assert document["tags"][0]["name"] == "orders"

    list_operation = document["paths"]["/api/v1/orders"]["get"]
    assert list_operation["operationId"] == "list_orders"
    assert list_operation["parameters"][0] == {
        "name": "status",
        "in": "query",
        "required": False,
        "schema": {"type": "string"},
    }
    assert list_operation["parameters"][1]["schema"]["default"] == 20
    assert list_operation["responses"]["200"]["content"]["application/json"]


def test_openapi3_path_parameter(spec):
    document = build_openapi3(spec)
    operation = document["paths"]["/api/v1/orders/{order_id}"]["get"]
    parameter = operation["parameters"][0]
    assert parameter["in"] == "path"
    assert parameter["required"] is True
    assert parameter["schema"] == {"type": "integer"}


def test_swagger2_structure(spec):
    document = build_swagger2(spec)
    assert document["swagger"] == "2.0"
    assert document["basePath"] == "/api/v1"
    assert document["host"] == "api.example.com"
    assert document["schemes"] == ["https"]

    operation = document["paths"]["/orders"]["get"]
    assert operation["produces"] == ["application/json"]
    assert operation["parameters"][1]["type"] == "integer"
    assert operation["parameters"][1]["default"] == 20


def test_swagger2_rejects_cookie_parameters(spec):
    spec.resources[0].parameters.append(
        spec.resources[0].parameters[0].model_copy(
            update={"name": "session", "location": "cookie"}
        )
    )
    with pytest.raises(GenerationError):
        build_swagger2(spec)


def test_markdown_structure(spec):
    document = build_markdown(spec)
    assert "# Orders API" in document
    assert "### `GET /api/v1/orders`" in document
    assert "| status | query | string | no |" in document
    assert "| order_id | path | integer | yes |" in document
    assert "| 200 | OK |" in document


def test_page_pagination_parameters(spec):
    document = build_openapi3(spec)
    parameters = document["paths"]["/api/v1/orders"]["get"]["parameters"]
    names = [parameter["name"] for parameter in parameters]
    assert names[-2:] == ["page", "size"]

    page = parameters[-2]["schema"]
    size = parameters[-1]["schema"]
    assert page["default"] == 1
    assert page["minimum"] == 1
    assert size["default"] == 20
    assert size["maximum"] == 200


def test_offset_pagination_parameters(spec):
    spec.pagination.style = "offset"
    document = build_openapi3(spec)
    names = [
        parameter["name"]
        for parameter in document["paths"]["/api/v1/orders"]["get"]["parameters"]
    ]
    assert "start" in names
    assert "size" in names
    assert "page" not in names


def test_pagination_does_not_duplicate_size(spec):
    spec.resources[0].parameters.append(
        Parameter(name="size", location="query", type="integer", default=10)
    )
    document = build_openapi3(spec)
    names = [
        parameter["name"]
        for parameter in document["paths"]["/api/v1/orders"]["get"]["parameters"]
    ]
    assert names.count("size") == 1
    assert "page" in names
