from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter
from pydantic.json_schema import GenerateJsonSchema, JsonSchemaValue, models_json_schema
from pydantic_core import core_schema

from adperf.contract.types import CONTRACT_VERSION, AnyEnvelope
from adperf.inputs.params import SCHEMA_MODELS, SCHEMA_TYPES

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "docs" / "contract" / "v1.schema.json"
READERS = (
    "Writers emit exactly the properties listed. "
    "A reader ignores any property it does not list, because a minor version may add one."
)
SCHEMA_ID = f"urn:adperf:contract:v{CONTRACT_VERSION.split('.')[0]}"


class AbsentNotNull(GenerateJsonSchema):
    def nullable_schema(self, schema: core_schema.NullableSchema) -> JsonSchemaValue:
        return self.generate_inner(schema["schema"])

    def default_schema(self, schema: core_schema.WithDefaultSchema) -> JsonSchemaValue:
        found = super().default_schema(schema)
        if found.get("default", 0) is None:
            del found["default"]
        return found


def generate() -> dict[str, Any]:
    schema = TypeAdapter(AnyEnvelope).json_schema()
    _, inputs = models_json_schema(
        [(model, "validation") for model in SCHEMA_MODELS],
        ref_template="#/$defs/{model}",
        schema_generator=AbsentNotNull,
    )
    schema["$defs"].update(inputs["$defs"])
    schema["$defs"].update(
        (name, TypeAdapter(kind).json_schema(schema_generator=AbsentNotNull))
        for name, kind in SCHEMA_TYPES.items()
    )
    return {"$id": SCHEMA_ID, "title": "adperf contract", "description": READERS, **schema}


def render() -> str:
    return json.dumps(generate(), indent=2, sort_keys=True) + "\n"


def main() -> None:
    SCHEMA_PATH.parent.mkdir(parents=True, exist_ok=True)
    SCHEMA_PATH.write_text(render(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
