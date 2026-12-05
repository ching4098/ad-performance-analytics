# The JSON contract

`src/adperf/contract/` holds the one typed JSON contract that other programs use to read adperf's answers. It is described in `docs/design/interface.md` (section "The contract"). This page covers the package, the version rule and how to regenerate the schema.

## Package

- `types.py` holds every wire type as a frozen pydantic model: `Say`, `Range`, the number states `Estimated`, `Settled` and `Unavailable`, the claims, one payload per command, and the `Envelope` that wraps each payload.
- `schema.py` builds the JSON Schema from those types and writes it to `docs/contract/v1.schema.json`.
- The package imports nothing from `adperf.engine`, `adperf.cli` or `adperf.warehouse`. The engine builds contract objects; the contract never reaches back.

## No nulls

No field is optional. Absence is a variant (`Estimated`, `Settled`, `Unavailable`; `ForecastClaim`, `RankedClaim`) or an empty list. Every model forbids extra keys, is strict about types, and rejects NaN and infinity. `tests/test_contract.py` walks the generated schema and fails on any null type, so a future `| None` fails CI.

## Version rule

`CONTRACT_VERSION` is a semver string and appears in every envelope as `contract`.

- Minor: add a field or a variant that an old reader can ignore.
- Major: remove, rename or retype a field, or add a required one. The new schema is `v2.schema.json`, kept beside `v1`.

## Regenerate the schema

After any change to `types.py`, run this from the repository root and commit the result:

```
python -m adperf.contract.schema
```

`tests/test_contract.py` regenerates the schema in memory and compares it with the committed file, so a type change without a regenerated schema fails the tests.

## Status

Unit 2 of the contract work. The engine does not build these types yet. The reason codes in `ReasonCode` are the two named in the design; typed unmet reasons in the engine add the rest.
