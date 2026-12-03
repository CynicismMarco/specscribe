import pytest

from specscribe.errors import FieldImportError
from specscribe.fields import import_fields, spec_to_yaml


def _write_csv(tmp_path, content: str):
    path = tmp_path / "fields.csv"
    path.write_text(content, encoding="utf-8")
    return path


def test_import_fields(tmp_path):
    path = _write_csv(
        tmp_path,
        "resource,column,type,required,description\n"
        "orders,order_id,integer,true,Order ID\n"
        "orders,created_at,datetime,false,Created at\n"
        "customers,email,string,false,Email\n",
    )

    spec = import_fields(path, title="Orders API", base_path="/api/v1")
    assert [resource.name for resource in spec.resources] == ["orders", "customers"]

    orders = spec.resources[0]
    assert orders.path == "/orders"
    assert [parameter.name for parameter in orders.parameters] == [
        "orderId",
        "createdAt",
    ]
    assert orders.parameters[0].type == "integer"
    assert orders.parameters[0].required is True
    assert orders.parameters[1].type == "string"
    assert orders.parameters[1].description == "Created at"

    customers = spec.resources[1]
    assert customers.parameters[0].name == "email"


def test_duplicate_parameter_after_normalization_is_rejected(tmp_path):
    path = _write_csv(
        tmp_path,
        "resource,column,type\n"
        "orders,order_id,integer\n"
        "orders,orderId,integer\n",
    )
    with pytest.raises(FieldImportError):
        import_fields(path)


def test_unknown_type_defaults_to_string(tmp_path):
    path = _write_csv(
        tmp_path,
        "resource,column,type\n"
        "orders,amount,money\n",
    )
    spec = import_fields(path)
    assert spec.resources[0].parameters[0].type == "string"


def test_required_values(tmp_path):
    path = _write_csv(
        tmp_path,
        "resource,column,required\n"
        "orders,status,yes\n"
        "orders,note,no\n",
    )
    spec = import_fields(path)
    parameters = {parameter.name: parameter for parameter in spec.resources[0].parameters}
    assert parameters["status"].required is True
    assert parameters["note"].required is False


def test_missing_headers_are_rejected(tmp_path):
    path = _write_csv(tmp_path, "foo,bar\none,two\n")
    with pytest.raises(FieldImportError):
        import_fields(path)


def test_missing_file_is_rejected(tmp_path):
    with pytest.raises(FieldImportError):
        import_fields(tmp_path / "missing.csv")


def test_csv_with_bom_is_read(tmp_path):
    path = tmp_path / "fields.csv"
    path.write_bytes(
        b"\xef\xbb\xbfresource,column,type\norders,order_id,integer\n"
    )
    spec = import_fields(path)
    assert spec.resources[0].parameters[0].name == "orderId"


def test_spec_to_yaml_contains_camel_case_fields(tmp_path):
    path = _write_csv(
        tmp_path,
        "resource,column,type\norders,order_id,integer\n",
    )
    content = spec_to_yaml(import_fields(path))
    assert "orderId" in content
    assert "order_id" not in content
