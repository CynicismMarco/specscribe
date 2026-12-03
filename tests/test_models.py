import pytest
from pydantic import ValidationError

from specscribe.models import ApiSpec, join_paths


def base_spec():
    return {
        "info": {"title": "Orders API", "version": "1.0.0"},
        "base_path": "/api/v1",
        "resources": [
            {
                "name": "list_orders",
                "path": "/orders",
                "parameters": [
                    {"name": "status", "location": "query", "type": "string"}
                ],
            }
        ],
    }


def test_valid_spec():
    spec = ApiSpec.model_validate(base_spec())
    assert spec.info.title == "Orders API"
    assert spec.resources[0].method == "GET"
    assert join_paths(spec.base_path, spec.resources[0].path) == "/api/v1/orders"


def test_duplicate_resource_names_are_rejected():
    raw = base_spec()
    raw["resources"].append(
        {"name": "list_orders", "path": "/other", "parameters": []}
    )
    with pytest.raises(ValidationError):
        ApiSpec.model_validate(raw)


def test_missing_path_parameter_is_rejected():
    raw = base_spec()
    raw["resources"][0]["path"] = "/orders/{order_id}"
    with pytest.raises(ValidationError):
        ApiSpec.model_validate(raw)


def test_path_parameter_is_forced_required():
    raw = base_spec()
    raw["resources"][0]["path"] = "/orders/{order_id}"
    raw["resources"][0]["parameters"] = [
        {
            "name": "order_id",
            "location": "path",
            "type": "integer",
            "required": False,
        }
    ]
    spec = ApiSpec.model_validate(raw)
    assert spec.resources[0].parameters[0].required is True


def test_base_path_must_start_with_slash():
    raw = base_spec()
    raw["base_path"] = "api/v1"
    with pytest.raises(ValidationError):
        ApiSpec.model_validate(raw)


def test_duplicate_parameter_names_are_rejected():
    raw = base_spec()
    raw["resources"][0]["parameters"].append(
        {"name": "status", "location": "query", "type": "string"}
    )
    with pytest.raises(ValidationError):
        ApiSpec.model_validate(raw)


def test_array_parameter_requires_items_type():
    raw = base_spec()
    raw["resources"][0]["parameters"] = [
        {"name": "ids", "location": "query", "type": "array"}
    ]
    with pytest.raises(ValidationError):
        ApiSpec.model_validate(raw)


def test_pagination_default_size_must_not_exceed_max():
    raw = base_spec()
    raw["pagination"] = {"default_size": 300, "max_size": 200}
    with pytest.raises(ValidationError):
        ApiSpec.model_validate(raw)


def test_duplicate_response_status_codes_are_rejected():
    raw = base_spec()
    raw["resources"][0]["responses"] = [
        {"status_code": 200, "description": "OK"},
        {"status_code": 200, "description": "Again"},
    ]
    with pytest.raises(ValidationError):
        ApiSpec.model_validate(raw)


def test_duplicate_operation_ids_are_rejected():
    raw = base_spec()
    raw["resources"].append(
        {"name": "other", "path": "/other", "operation_id": "list_orders"}
    )
    with pytest.raises(ValidationError):
        ApiSpec.model_validate(raw)


def test_empty_enum_is_rejected():
    raw = base_spec()
    raw["resources"][0]["parameters"][0]["enum"] = []
    with pytest.raises(ValidationError):
        ApiSpec.model_validate(raw)
