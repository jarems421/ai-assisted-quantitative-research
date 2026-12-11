# W0 — Contracts and schema registry

## Mission

Freeze the names, fields and refusal codes that 24 work packages will use. This workstream adds no scientific behaviour. It prevents 24 agents from inventing three spellings of the same field.

## Read first

- `../FINAL_IMPLEMENTATION_SPECIFICATION.md`, WP-00.
- `../INTERFACE_AND_SCHEMA_CONTRACTS.md`, all sections.
- `../WORKSTREAM_DEPENDENCIES.md`, §2.
- `src/research/artifact_v1/` (existing write and hash helpers).
- `src/research/lab_v1/__init__.py` (the error type and `need`).

## Branch and ownership

Branch `impl/v1-contracts`, cut from `development/v1-implementation`.

You own:

- new `src/research/artifact_v1/schemas.py`;
- new `src/research/lab_v1/contracts_v003.py`;
- new `tests/test_schema_registry_v003.py`.

You must not edit any existing module, any V001/V002 schema, any test or any document. You may read everything.

## Tasks

1. **Schema registry.** Implement `SCHEMAS`, `register`, `validate`, `canonical_bytes`, `content_sha256`, `refuse`, `safe_relative`, `atomic_write_once`. Strict validation. A schema entry has `version`, `required`, `optional`, `enums`, `refusals`, `frozen`.
2. **Versioned names.** Register every schema in `INTERFACE_AND_SCHEMA_CONTRACTS.md` §2–§15. Do not add a field that the contract does not name. Do not omit one.
3. **Helpers.** `safe_relative(base, value)` must reject an absolute path, a drive letter, a UNC path, `..`, a resolved path outside the base, a symlink or junction, and a casefold collision. `atomic_write_once` must use `O_CREAT|O_EXCL`, flush, fsync and leave no manifest after a simulated crash.
4. **Error type.** One `ResearchError` with a stable code and a detail string. The existing `LabError` may be aliased; do not break its callers.
5. **Source scan test.** The test scans `src/` for `SCHEMA = "..."` constants and fails if one is not registered.
6. **Contract check test.** The test compares the registry keys with the contract document's headings. A missing or extra schema fails.

## Refusals

`SCHEMA_UNKNOWN`, `SCHEMA_FIELD_UNKNOWN`, `SCHEMA_FIELD_MISSING`, `SCHEMA_TYPE`, `SCHEMA_ENUM`, `SCHEMA_NOT_REGISTERED`, `PATH_ABSOLUTE`, `PATH_ESCAPE`, `PATH_SYMLINK`, `PATH_CASE_COLLISION`, `WRITE_PARTIAL`.

## Tests

`tests/test_schema_registry_v003.py`:

- unknown field refused;
- missing field refused;
- bad enum refused;
- canonical hash stable across insertion order;
- same value, different dict order, same hash;
- `safe_relative` refuses `../`, `C:\x`, `\\server\share`, a junction and `E01/e01`;
- `atomic_write_once` leaves no file after an injected write failure;
- no unregistered schema constant;
- registry equals the contract.

## Acceptance — G0

- `python -s -m unittest tests.test_schema_registry_v003 -v` passes.
- Every schema in the contract is registered, and no other schema is.
- The integration agent has the frozen contract and every workstream has been told.
- No production behaviour changed.

## Prohibited

- Adding a schema field "for later".
- Migrating a V001/V002 record.
- Adding a second error hierarchy.
- Editing an existing module.

## Report

State the files, the tests and their output, the schema list, any contract ambiguity you resolved (and how), and anything the integration agent must tell the other workstreams.
