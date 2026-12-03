import json

from specscribe.cli import main
from specscribe.loader import load_spec


def _init(tmp_path):
    config = tmp_path / "api.yaml"
    assert main(["init", "-o", str(config)]) == 0
    return config


def test_init_and_validate(tmp_path, capsys):
    config = _init(tmp_path)
    assert main(["validate", "-c", str(config)]) == 0
    output = capsys.readouterr().out
    assert "ok  Example API 0.1.0" in output
    assert "ok  GET /api/v1/orders" in output


def test_init_refuses_overwrite(tmp_path):
    config = _init(tmp_path)
    assert main(["init", "-o", str(config)]) == 1
    assert main(["init", "-o", str(config), "--force"]) == 0


def test_generate_openapi3(tmp_path):
    config = _init(tmp_path)
    output = tmp_path / "openapi.json"
    assert main(["generate", "-c", str(config), "-f", "openapi3", "-o", str(output)]) == 0

    document = json.loads(output.read_text(encoding="utf-8"))
    assert document["openapi"] == "3.1.0"
    assert "/api/v1/orders" in document["paths"]
    assert "/api/v1/orders/{order_id}" in document["paths"]


def test_generate_swagger2(tmp_path):
    config = _init(tmp_path)
    output = tmp_path / "swagger.json"
    assert main(["generate", "-c", str(config), "-f", "swagger2", "-o", str(output)]) == 0

    document = json.loads(output.read_text(encoding="utf-8"))
    assert document["swagger"] == "2.0"
    assert document["basePath"] == "/api/v1"
    assert "/orders" in document["paths"]


def test_generate_markdown(tmp_path):
    config = _init(tmp_path)
    output = tmp_path / "api.md"
    assert main(["generate", "-c", str(config), "-f", "markdown", "-o", str(output)]) == 0

    content = output.read_text(encoding="utf-8")
    assert "# Example API" in content
    assert "| order_id | path | integer | yes |" in content


def test_generate_with_custom_template(tmp_path):
    config = _init(tmp_path)
    template = tmp_path / "spec.jinja2"
    template.write_text("{{ spec.info.title }}", encoding="utf-8")
    output = tmp_path / "spec.txt"
    assert (
        main(
            [
                "generate",
                "-c",
                str(config),
                "-f",
                "template",
                "--template",
                str(template),
                "-o",
                str(output),
            ]
        )
        == 0
    )
    assert output.read_text(encoding="utf-8") == "Example API"


def test_fields_command(tmp_path):
    csv_path = tmp_path / "fields.csv"
    csv_path.write_text(
        "resource,column,type,required\n"
        "orders,order_id,integer,true\n"
        "orders,created_at,datetime,false\n",
        encoding="utf-8",
    )
    output = tmp_path / "api.yaml"
    assert (
        main(
            [
                "fields",
                "-i",
                str(csv_path),
                "-o",
                str(output),
                "--title",
                "Orders API",
            ]
        )
        == 0
    )

    spec = load_spec(output)
    assert spec.info.title == "Orders API"
    assert spec.resources[0].parameters[0].name == "orderId"


def test_fields_markdown(tmp_path):
    csv_path = tmp_path / "fields.csv"
    csv_path.write_text(
        "resource,column,type,required,description\n"
        "orders,order_id,integer,true,Order identifier\n",
        encoding="utf-8",
    )
    output = tmp_path / "api.md"
    assert (
        main(
            [
                "fields",
                "-i",
                str(csv_path),
                "--format",
                "markdown",
                "-o",
                str(output),
                "--title",
                "Orders API",
            ]
        )
        == 0
    )

    content = output.read_text(encoding="utf-8")
    assert "# Orders API" in content
    assert "| orderId | query | integer | yes | Order identifier |" in content


def test_invalid_config_returns_one(tmp_path, capsys):
    config = tmp_path / "bad.yaml"
    config.write_text("info: {}\nresources: []\n", encoding="utf-8")
    assert main(["validate", "-c", str(config)]) == 1
    assert "error:" in capsys.readouterr().err
