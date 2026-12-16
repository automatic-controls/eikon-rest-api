#!/usr/bin/env python3
"""Convert the EIKON OCL language help page to Markdown.

Source:
  EIKON help page logicbuilder/25367.htm

Run with BeautifulSoup available:
  uv run --with beautifulsoup4 python tools/build_ocl_reference.py --help-html <path>
"""

from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

DEFAULT_DOCS = Path(__file__).resolve().parents[1] / "docs" / "ocl-reference.md"
DEFAULT_PACKAGE_MD = (
    Path(__file__).resolve().parents[1]
    / "mcp"
    / "src"
    / "eikon_mcp"
    / "data"
    / "ocl-reference.md"
)

SAMPLE_OCL = """// Enter OCL program here
TITLE MAXST_ADJ
AINPUT MAXST_FAN6 "Max Space Temp for Fan 6"
AINPUT CLRQ_FAN6 "Number of cooling requests for Fan 6"
AOUTPUT C3 "Intermediate calc"

EVERY 1 M DO
BEGIN
C3=0
IF MAXST_FAN6>74 THEN
BEGIN
C3=(MAXST_FAN6-74) * (2+CLRQ_FAN6/2)
C3=MIN(C3,12)
END
END EVERY
EXITPROG
"""

SAMPLE_OCL_11 = """TITLE MAXST_ADJ
AINPUT MAXST_FAN6,CLRQ_FAN6
AOUTPUT C3

EVERY 1 M DO
BEGIN
C3=0
IF MAXST_FAN6>74 THEN
BEGIN
C3=(MAXST_FAN6-74) * (2+CLRQ_FAN6/2)
C3=MIN(C3,12)
END
END EVERY
EXITPROG
"""

SAMPLE_MARKDOWN = f"""### Sample program

Transcribed from the EIKON help screenshot:

```ocl
{SAMPLE_OCL.rstrip()}
```

`TITLE`, the two `AINPUT` lines, and `AOUTPUT` form the variable declaration
section. `EVERY...DO` is a programming structure, `MIN` is a function, and
`EXITPROG` ends execution.

**EIKON 11.0.002 note:** the screenshot shows quoted descriptions after the
`AINPUT`/`AOUTPUT` names. The OCL compiler in this build treats each quoted
string as another declaration name, producing extra inputs/outputs. For this
build, use comma-separated names and put descriptions in the property editor
or a `PAR`/`VAR` declaration:

```ocl
{SAMPLE_OCL_11.rstrip()}
```
"""


def _text(node) -> str:
    """Flatten inline HTML to Markdown-ish text."""
    from bs4 import NavigableString, Tag

    if isinstance(node, NavigableString):
        return re.sub(r"\s+", " ", str(node))
    if not isinstance(node, Tag):
        return ""

    name = node.name.lower()
    if name == "br":
        return "\n"
    if name in {"script", "style"}:
        return ""
    if name == "img":
        alt = node.get("alt") or "image"
        return f" _[{alt}]_ "
    if name == "code":
        value = node.get_text(" ", strip=True)
        return f"`{value}`" if value else ""
    if name in {"strong", "b"}:
        value = _text_children(node).strip()
        return f"**{value}**" if value else ""
    if name in {"em", "i"}:
        value = _text_children(node).strip()
        return f"*{value}*" if value else ""
    if name == "a":
        return _text_children(node).strip()
    if name in {"ul", "ol"}:
        return " " + _list_text(node) + " "
    if name in {"p", "div"}:
        return _text_children(node).strip()
    return _text_children(node)


def _text_children(node) -> str:
    return "".join(_text(child) for child in node.children)


def _clean_text(value: str) -> str:
    value = html.unescape(value)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r" *\n *", "\n", value)
    return value.strip()


def _list_text(node, indent: int = 0) -> str:
    from bs4 import Tag

    items = []
    ordered = node.name.lower() == "ol"
    for index, li in enumerate(node.find_all("li", recursive=False), start=1):
        marker = f"{index}." if ordered else "-"
        text = _clean_text(
            "".join(
                _text(child)
                for child in li.children
                if not (isinstance(child, Tag) and child.name.lower() in {"ul", "ol"})
            )
        )
        nested = li.find_all(["ul", "ol"], recursive=False)
        for sub in nested:
            text += " " + _list_text(sub, indent + 2)
        items.append(" " * indent + f"{marker} {text}")
    return "\n".join(items)


def _cell_text(cell) -> str:
    from bs4 import Tag

    parts = []
    for child in cell.children:
        if not isinstance(child, Tag):
            value = _clean_text(str(child))
            if value:
                parts.append(value)
            continue
        name = child.name.lower()
        if name in {"ul", "ol"}:
            parts.append(_list_text(child))
        elif name == "pre":
            parts.append("```\n" + child.get_text("\n", strip=False).strip() + "\n```")
        else:
            value = _clean_text(_text(child))
            if value:
                parts.append(value)
    text = "<br>".join(parts)
    return text.replace("|", r"\|").replace("\n", "<br>")


def _table_markdown(table) -> str:
    rows = []
    for tr in table.find_all("tr"):
        cells = tr.find_all(["th", "td"], recursive=False)
        if not cells:
            continue
        rows.append([_cell_text(cell) for cell in cells])
    if not rows:
        return ""
    width = max(len(row) for row in rows)
    rows = [row + [""] * (width - len(row)) for row in rows]
    header = rows[0]
    body = rows[1:]
    lines = [
        "| " + " | ".join(header) + " |",
        "|" + "|".join(["---"] * width) + "|",
    ]
    for row in body:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def convert(help_file: Path) -> str:
    from bs4 import BeautifulSoup

    raw = help_file.read_text(encoding="iso-8859-1")
    soup = BeautifulSoup(raw, "html.parser")
    body = soup.body or soup

    lines: list[str] = []
    seen_headings: set[str] = set()

    def emit_block(node) -> None:
        from bs4 import Tag

        if not isinstance(node, Tag):
            value = _clean_text(str(node))
            if value:
                lines.append(value)
            return
        name = node.name.lower()
        if name in {"script", "style", "img"}:
            return
        if name in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            level = max(1, min(3, int(name[1]) - 1))
            title = _clean_text(_text_children(node))
            if title:
                key = title.lower()
                if key not in seen_headings:
                    seen_headings.add(key)
                    lines.extend(["", "#" * level + " " + title, ""])
            return
        if name == "p":
            value = _clean_text(_text(node))
            if value:
                lines.extend([value, ""])
            return
        if name in {"ul", "ol"}:
            value = _list_text(node)
            if value:
                lines.extend([value, ""])
            return
        if name == "table":
            classes = node.get("class") or []
            if isinstance(classes, str):
                classes = classes.split()
            if "tableintopic" in classes:
                value = _table_markdown(node)
                if value:
                    lines.extend([value, ""])
                return
            # Layout table: recurse into its cells so headings and nested
            # topic tables are preserved instead of becoming one giant row.
            for child in node.children:
                emit_block(child)
            return
        if name == "pre":
            lines.extend(["```", node.get_text("\n", strip=False).strip(), "```", ""])
            return
        for child in node.children:
            emit_block(child)

    emit_block(body)
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"
    sample_marker = "### Sample program\n\n_[Sample OCL program]_"
    if sample_marker not in text:
        raise ValueError(
            "OCL help format changed: expected sample-program placeholder was not found"
        )
    text = text.replace(sample_marker, SAMPLE_MARKDOWN.strip())
    header = (
        "# EIKON OCL reference\n\n"
        f"Converted from `{help_file.name}`. OCL is the Operator's Control "
        "Language microblock: it defines its own inputs, outputs, parameters, "
        "and execution sequence.\n\n"
        "Use this with `eikon_add_microblock(type=\"ocl\")` and set the OCL "
        "program through the `ocl text` property. The reference below "
        "covers declaration terms, predefined symbols, system variables, "
        "functions, control structures, and operators.\n"
    )
    return header + "\n" + text


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--help-html",
        type=Path,
        required=True,
        help="Path to EIKON's LogicBuilder OCL help page (25367.htm).",
    )
    parser.add_argument("--docs", type=Path, default=DEFAULT_DOCS)
    parser.add_argument("--package-md", type=Path, default=DEFAULT_PACKAGE_MD)
    args = parser.parse_args()

    if not args.help_html.is_file():
        raise SystemExit(f"OCL help page not found: {args.help_html}")

    markdown = convert(args.help_html)
    args.docs.parent.mkdir(parents=True, exist_ok=True)
    args.docs.write_text(markdown, encoding="utf-8")
    args.package_md.parent.mkdir(parents=True, exist_ok=True)
    args.package_md.write_text(markdown, encoding="utf-8")
    print(f"Wrote {len(markdown)} bytes to {args.docs}")
    print(f"Wrote {args.package_md}")


if __name__ == "__main__":
    main()
