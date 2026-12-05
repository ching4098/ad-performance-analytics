from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter

from adperf.contract.types import CONTRACT_VERSION, AnyEnvelope

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "docs" / "contract" / "v1.schema.json"
SCHEMA_ID = f"https://adperf.dev/contract/v{CONTRACT_VERSION.split('.')[0]}"


def generate() -> dict[str, Any]:
    schema = TypeAdapter(AnyEnvelope).json_schema()
    return {"$id": SCHEMA_ID, "title": "adperf contract", **schema}


def render() -> str:
    return json.dumps(generate(), indent=2, sort_keys=True) + "\n"


def main() -> None:
    SCHEMA_PATH.parent.mkdir(parents=True, exist_ok=True)
    SCHEMA_PATH.write_text(render(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
