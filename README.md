# leaf

Shared JSON Schema definitions and generated data types for the `me-inn` ecosystem. Each service keeps its own database; only the data contract is shared.

## Overview

When multiple services exchange records, redeclaring payload types independently across repositories causes drift. `pkg-leaf` defines each contract once under `schemas/` and generates language-specific types for Dart, Rust, TypeScript, and Python.

## Repository Layout

- `schemas/*.v1.json`: Hand-authored JSON Schema definitions (60 files, including `common.v1.json` for shared `TaxIdentifier`, `ContactPoint`, and `LocalIds` definitions).
- `generated/dart/`: Generated Dart models.
- `generated/rust/`: Generated Rust structs (`serde`, `Debug`, `Clone`).
- `generated/typescript/`: Generated TypeScript types and barrel export (`index.ts`).
- `generated/python/`: Generated Python dataclasses and package export (`__init__.py`).
- `generate.sh`: Regenerates all targets from `schemas/*.v1.json` using `quicktype@23`.
- `scripts/validate_schemas.py`: Validates JSON syntax, required metadata, `$ref` resolution, and generated-file parity.

## Generating Types

Never edit files under `generated/` manually. Modify the schema in `schemas/` and run:

```bash
./generate.sh
python3 scripts/validate_schemas.py
```

CI (`.github/workflows/check.yml`) regenerates every target and fails if `git diff` is non-empty, validates all `$ref` pointers, installs and imports the Python `leaf` package, and type-checks `generated/typescript/index.ts`.

## Design Conventions

- **Edges as separate schemas**: Relationships such as `membership` (person and organization) and `participation` (organization and context) are modeled as dedicated schemas rather than columns on `organization` or `person`.
- **Identity keys**: Actors are identified across systems by their Ed25519 wallet public key; `localIds` maps system-specific identifiers when no key exists yet.
- **Validation rules live outside generated types**: Generated types represent structure only. Domain invariants (such as rejecting blank names) belong in hand-written domain constructors or validators alongside the generated types.
- **No authentication secrets in shared schemas**: `person.v1.json` excludes password hashes, reset tokens, and auth provider credentials.
- **Event payload casing**: General schemas use `camelCase`. Event schemas (`creative-event` and its payload schemas) use `snake_case` to match the signed Liquid event envelope fields (`event_id`, `occurred_at`, `event_type`, `owner_unit_ref`).
- **Schema versioning**: Breaking changes add a new versioned file (for example, `organization.v2.json`) alongside `v1` rather than mutating existing `v1` schemas. Note that `generate.sh` currently processes `schemas/*.v1.json` only.

## Installation

### TypeScript (`@me-inn/leaf`)

```bash
npm install github:me-inn/pkg-leaf
```

```ts
import type { Organization, Person } from '@me-inn/leaf';
```

### Python (`me-inn-leaf`)

```bash
pip install git+https://github.com/me-inn/pkg-leaf
```

```python
from leaf import Notice
```

## Branches

`main` holds the schemas and generated outputs. `docs` holds supplementary documents.

## License

MIT. See `LICENSE`.
