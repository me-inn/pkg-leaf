"""Validate pkg-leaf JSON Schemas, $ref targets, and generated target parity."""

from __future__ import annotations

import json
import pathlib
import py_compile
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEMAS_DIR = ROOT / "schemas"
GENERATED_DIR = ROOT / "generated"


def _resolve_pointer(doc: dict, pointer: str) -> bool:
    if not pointer:
        return True
    current: object = doc
    for segment in pointer.lstrip("/").split("/"):
        key = segment.replace("~1", "/").replace("~0", "~")
        if not isinstance(current, dict) or key not in current:
            return False
        current = current[key]
    return True


def _collect_refs(obj: object, out: list[str]) -> None:
    if isinstance(obj, dict):
        ref = obj.get("$ref")
        if isinstance(ref, str):
            out.append(ref)
        for value in obj.values():
            _collect_refs(value, out)
    elif isinstance(obj, list):
        for item in obj:
            _collect_refs(item, out)


def validate_schemas() -> list[str]:
    errors: list[str] = []
    docs: dict[pathlib.Path, dict] = {}
    seen_ids: dict[str, pathlib.Path] = {}

    schema_files = sorted(SCHEMAS_DIR.glob("*.json"))
    if not schema_files:
        return ["No schema files found in schemas/."]

    for path in schema_files:
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            errors.append(f"{path.name}: invalid JSON ({exc})")
            continue
        if not isinstance(doc, dict):
            errors.append(f"{path.name}: root must be a JSON object")
            continue
        docs[path] = doc

        for field in ("$schema", "$id", "description"):
            if not doc.get(field):
                errors.append(f"{path.name}: missing required field {field!r}")
        if path.name != "common.v1.json" and not doc.get("title"):
            errors.append(f"{path.name}: missing required field 'title'")

        schema_id = doc.get("$id")
        if isinstance(schema_id, str):
            if schema_id in seen_ids:
                errors.append(f"{path.name}: duplicate $id {schema_id!r} (also in {seen_ids[schema_id].name})")
            seen_ids[schema_id] = path

    for path, doc in docs.items():
        refs: list[str] = []
        _collect_refs(doc, refs)
        for ref in refs:
            file_part, _, pointer = ref.partition("#")
            target_path = (path.parent / file_part).resolve() if file_part else path
            if target_path not in docs:
                errors.append(f"{path.name}: unresolved $ref file {ref!r}")
                continue
            if pointer and not _resolve_pointer(docs[target_path], pointer):
                errors.append(f"{path.name}: unresolved $ref pointer {ref!r}")

    for path in sorted(SCHEMAS_DIR.glob("*.v1.json")):
        if path.name == "common.v1.json":
            continue
        stem = path.name.removesuffix(".v1.json")
        py_stem = stem.replace("-", "_")
        expected = [
            GENERATED_DIR / "dart" / f"{stem}.dart",
            GENERATED_DIR / "rust" / f"{stem}.rs",
            GENERATED_DIR / "typescript" / f"{stem}.ts",
            GENERATED_DIR / "python" / f"{py_stem}.py",
        ]
        for target in expected:
            if not target.exists():
                errors.append(f"{path.name}: missing generated file {target.relative_to(ROOT)}")

    for py_file in sorted((GENERATED_DIR / "python").glob("*.py")):
        try:
            py_compile.compile(str(py_file), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"{py_file.relative_to(ROOT)}: syntax error ({exc})")

    return errors


def main() -> int:
    errors = validate_schemas()
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print(f"Validated {len(list(SCHEMAS_DIR.glob('*.json')))} schemas and generated targets cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
