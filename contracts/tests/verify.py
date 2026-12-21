"""Exercise the same v1 cases with either Python jsonschema or the C++ probe."""

import argparse
import json
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT.parent / "docs" / "contracts"
VERSIONS = {"project": "format_version", "run": "archive_version", "message": "version"}
type Record = dict[str, Any]
type Case = tuple[str, bool, Record]


def read(path: Path) -> Record:
    return json.loads(path.read_text(encoding="utf-8"))


def mutations(value: Record) -> Iterator[tuple[str, Record]]:
    """Each v1 object is closed and all fields of a given variant are required."""
    yield "extra", {**value, "unexpected": True}
    for key, item in value.items():
        yield f"missing-{key}", {k: v for k, v in value.items() if k != key}
        if isinstance(item, dict):
            for label, changed in mutations(item):
                yield f"{key}.{label}", {**value, key: changed}


def examples(kind: str) -> Iterator[Case]:
    fixtures = read(ROOT / "examples" / "v1" / f"{kind}.json")
    if not fixtures["valid"] or not fixtures["invalid"]:
        raise ValueError(f"Missing examples for {kind}")
    for label, value in fixtures["valid"].items():
        yield label, True, value
        for mutation, changed in mutations(value):
            yield f"{label}.{mutation}", False, changed
        for version in (0, 2):
            yield f"{label}.version-{version}", False, {**value, VERSIONS[kind]: version}
    for label, value in fixtures["invalid"].items():
        yield label, False, value

    if kind == "run":
        run = fixtures["valid"]["manifest"]
        alternatives = {
            "distance": "km",
            "speed": "km/s",
            "duration": "ms",
            "angle": "deg",
            "data": "bit",
            "rate": "Mbps",
        }
        for key, unit in alternatives.items():
            yield f"wrong-{key}-unit", False, {**run, "units": {**run["units"], key: unit}}

    pages = {"project": "工程文件协议.md", "message": "IPC通信协议.md"}
    if kind in pages:
        page = (DOCS / pages[kind]).read_text(encoding="utf-8")
        blocks = re.findall(r"```json\n(.*?)\n```", page, re.DOTALL)
        if not blocks:
            raise ValueError(f"No JSON example in {pages[kind]}")
        for i, block in enumerate(blocks):
            yield f"docs-{i}", True, json.loads(block)


def field_rows(schema: Record, obj: Record, prefix: str = "") -> Iterator[str]:
    for name, prop in obj["properties"].items():
        path = prefix + name
        if "$ref" in prop:
            prop = schema["$defs"][prop["$ref"].split("/")[-1]]
        if prop.get("type") == "object":
            yield from field_rows(schema, prop, path + ".")
            continue
        if "const" in prop:
            rule = json.dumps(prop["const"])
        elif "enum" in prop:
            rule = " / ".join(prop["enum"])
        else:
            rule = prop.get("format", prop["type"])
        required = "是" if name in obj["required"] else "否"
        yield f"| `{path}` | {required} | `{rule}` |"


def reference(schemas: dict[str, Record]) -> str:
    lines = [
        "# v1 字段表",
        "",
        "由 `contracts/tests/verify.py --write-doc` 生成。表中列出叶字段，父对象均必填。取值范围与完整约束见各节链接。",
    ]
    for name, schema in schemas.items():
        for variant in schema.get("oneOf", [schema]):
            fields = variant["properties"]
            title = fields.get("method", fields.get("event", {})).get("const", name)
            if "result" in fields or "error" in fields:
                title = "response.result" if "result" in fields else "response.error"
            lines.extend(
                [
                    "",
                    f"## [{title}](../../contracts/schemas/v1/{name}.schema.json)",
                    "",
                    "| 字段 | 必填 | 类型或限定值 |",
                    "|---|---|---|",
                    *field_rows(schema, variant),
                ]
            )
    lines.extend(
        [
            "",
            "---",
            "",
            "[数据契约总览](数据契约总览.md) · [文档地图](../README.md) · [当前进度](../planning/STATUS.md)",
            "",
        ]
    )
    return "\n".join(lines)


def python_results(batch: list[Record]) -> str:
    from jsonschema import Draft202012Validator, FormatChecker

    results: list[str] = []
    for group in batch:
        schema = group["schema"]
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        results.extend("1" if validator.is_valid(value) else "0" for value in group["values"])
    return "".join(results)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--cpp", type=Path, help="Use a compiled jsoncons probe instead of jsonschema"
    )
    parser.add_argument("--write-doc", action="store_true", help="Regenerate the v1 field table")
    args = parser.parse_args()
    schemas = {k: read(ROOT / "schemas" / "v1" / f"{k}.schema.json") for k in VERSIONS}
    batch: list[Record] = []
    expected = {}
    for kind, schema in schemas.items():
        cases = list(examples(kind))
        batch.append({"schema": schema, "values": [value for _, _, value in cases]})
        for label, valid, _ in cases:
            key = f"{kind}.{label}"
            if key in expected:
                raise ValueError(f"Duplicate case {key}")
            expected[key] = "1" if valid else "0"

    payload = json.dumps(batch, allow_nan=False)
    if args.cpp:
        results = subprocess.run(
            [args.cpp], input=payload, text=True, stdout=subprocess.PIPE, timeout=45, check=True
        ).stdout
    else:
        results = python_results(batch)
    if len(results) != len(expected):
        raise SystemExit(f"Expected {len(expected)} verdicts, received {len(results)}")
    failures = [
        f"{name}: expected {want}, got {got}"
        for (name, want), got in zip(expected.items(), results, strict=True)
        if want != got
    ]
    if failures:
        raise SystemExit("\n".join(failures))
    if json.dumps(batch, allow_nan=False) != payload:
        raise SystemExit("Validation modified its inputs")

    table = DOCS / "v1字段表.md"
    rendered = reference(schemas)
    if args.write_doc:
        table.write_text(rendered, encoding="utf-8", newline="\n")
    if not table.exists() or table.read_text(encoding="utf-8") != rendered:
        raise SystemExit("Regenerate v1 contract documentation with --write-doc")
    passed = sum(value == "1" for value in expected.values())
    print(
        f"{'jsoncons' if args.cpp else 'jsonschema'}: {len(expected)} cases passed ({passed} valid, {len(expected) - passed} invalid)"
    )


if __name__ == "__main__":
    main()
