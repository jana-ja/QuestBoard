import json
from pathlib import Path

from quest_board.export_openapi import export_openapi


def test_export_openapi_writes_health_path(tmp_path: Path) -> None:
    output = tmp_path / "openapi.json"

    export_openapi(output)

    schema = json.loads(output.read_text(encoding="utf-8"))
    assert "/api/health" in schema["paths"]
