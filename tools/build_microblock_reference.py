#!/usr/bin/env python3
"""Build the EIKON microblock reference from the installed EIKON help file.

Source (EIKON 11.0.002):
  resources/logicbuilder/plugins/script/help/content/mbdetails.html

The generated Markdown is for humans/AI agents; the JSON is consumed by the
MCP wrapper's eikon_get_microblock_reference tool.

Usage:
  python tools/build_microblock_reference.py --help-html <path>
"""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path

DEFAULT_DOCS = Path(__file__).resolve().parents[1] / "docs" / "microblock-reference.md"
DEFAULT_JSON = (
    Path(__file__).resolve().parents[1]
    / "mcp"
    / "src"
    / "eikon_mcp"
    / "data"
    / "microblocks.json"
)
DEFAULT_PACKAGE_MD = DEFAULT_JSON.parent / "microblock-reference.md"


def text_of(fragment: str) -> str:
    value = re.sub(r"<[^>]+>", " ", fragment)
    value = html.unescape(value)
    return re.sub(r"\s+", " ", value).strip()


def parse_reference(raw: str) -> list[dict]:
    section_re = re.compile(
        r'<h2>\s*<a name="([^"]+)">(.*?)</a>\s*</h2>(.*?)(?=<h2>\s*<a name=|</body>)',
        re.IGNORECASE | re.DOTALL,
    )
    type_re = re.compile(r"Type:\s*([A-Za-z0-9_$]+)", re.IGNORECASE)
    table_re = re.compile(
        r'<table class="optable">.*?<tbody>(.*?)</tbody>.*?</table>',
        re.IGNORECASE | re.DOTALL,
    )
    row_re = re.compile(r"<tr[^>]*>(.*?)</tr>", re.IGNORECASE | re.DOTALL)
    cell_re = re.compile(r"<td[^>]*>(.*?)</td>", re.IGNORECASE | re.DOTALL)

    entries: list[dict] = []
    for anchor, name_fragment, body in section_re.findall(raw):
        name = text_of(name_fragment)
        if not name:
            continue
        type_match = type_re.search(text_of(body))
        properties: list[str] = []
        table_match = table_re.search(body)
        if table_match:
            for row in row_re.findall(table_match.group(1)):
                cells = cell_re.findall(row)
                if cells:
                    prop = text_of(cells[0])
                    if prop and prop not in properties:
                        properties.append(prop)
        entries.append(
            {
                "type": type_match.group(1) if type_match else None,
                "name": name,
                "properties": properties,
            }
        )
    entries.sort(
        key=lambda item: (item["name"].lower(), (item["type"] or "").lower())
    )
    return entries


def md_code(value: str) -> str:
    text = re.sub(r"\s+", " ", str(value)).strip()
    longest = max((len(run.group(0)) for run in re.finditer(r"`+", text)), default=0)
    fence = "`" * (longest + 1)
    if text.startswith("`") or text.endswith("`"):
        return f"{fence} {text} {fence}"
    return f"{fence}{text}{fence}"


def md_cell(value: str) -> str:
    return re.sub(r"\s+", " ", str(value)).replace("|", r"\|").strip()


def build_markdown(entries: list[dict], source: Path) -> str:
    lines = [
        "# EIKON microblock reference",
        "",
        "Generated from the EIKON LogicBuilder script-plugin reference "
        f"({md_code(source.name)}).",
        "Use these type IDs with `POST /v1/microblocks` (REST) or "
        "`eikon_add_microblock` (MCP).",
        "",
        "Property names are the lower-case external names accepted by "
        "`Microblock.setPropertyValue()`; use `eikon_get_microblock` on an "
        "existing microblock to see its current values.",
        "",
        "Availability depends on the EIKON license, application, and control "
        "program type. The API's `/v1/types` endpoint is authoritative for the "
        "current program.",
        "",
        "## Index",
        "",
        "| Type | Microblock | Properties |",
        "|---|---|---|",
    ]
    for item in entries:
        lines.append(
            f"| {md_code(item['type'])} | {md_cell(item['name'])} | {len(item['properties'])} |"
        )

    lines.extend(["", "## Details", ""])
    current_letter = None
    for item in entries:
        letter = item["name"][:1].upper()
        if letter != current_letter:
            current_letter = letter
            lines.extend([f"### {current_letter}", ""])
        lines.append(f"#### {md_cell(item['name'])}")
        lines.append("")
        lines.append(f"- Type: {md_code(item['type'])}")
        if item["properties"]:
            props = ", ".join(md_code(prop) for prop in item["properties"])
            lines.append(f"- Properties: {props}")
        else:
            lines.append("- Properties: none listed")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--help-html",
        type=Path,
        required=True,
        help="Path to EIKON's script-plugin mbdetails.html help file.",
    )
    parser.add_argument("--docs", type=Path, default=DEFAULT_DOCS)
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--package-md", type=Path, default=DEFAULT_PACKAGE_MD)
    args = parser.parse_args()

    if not args.help_html.is_file():
        raise SystemExit(f"Reference HTML not found: {args.help_html}")

    raw = args.help_html.read_text(encoding="utf-8", errors="replace")
    entries = parse_reference(raw)
    if not entries:
        raise SystemExit("No microblock sections found; the help format changed")

    missing_types = [item["name"] for item in entries if not item["type"]]
    if missing_types:
        raise SystemExit(f"Sections without a Type: {missing_types}")

    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.docs.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(
        json.dumps(
            {
                "source": args.help_html.name,
                "note": (
                    "Generated from the EIKON LogicBuilder script-plugin "
                    "mbdetails.html. Availability depends on license, "
                    "application, and control program type."
                ),
                "count": len(entries),
                "microblocks": entries,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    args.docs.write_text(build_markdown(entries, args.help_html), encoding="utf-8")
    args.package_md.parent.mkdir(parents=True, exist_ok=True)
    args.package_md.write_text(build_markdown(entries, args.help_html), encoding="utf-8")
    print(f"Wrote {len(entries)} microblocks to {args.docs}")
    print(f"Wrote {args.package_md}")
    print(f"Wrote {args.json}")


if __name__ == "__main__":
    main()
