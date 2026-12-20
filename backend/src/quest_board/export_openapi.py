"""Write the OpenAPI description of the API to a file without starting a server.

Usage: uv run python -m quest_board.export_openapi <output-path>
"""

import json
import sys
from pathlib import Path

from quest_board.main import create_app


def export_openapi(output: Path) -> None:
    schema = create_app().openapi()
    text = json.dumps(schema, indent=2, ensure_ascii=False) + "\n"
    output.write_text(text, encoding="utf-8")


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: python -m quest_board.export_openapi <output-path>")
    export_openapi(Path(sys.argv[1]))


if __name__ == "__main__":
    main()
