"""Thin MCP wrapper around the EIKON LogicBuilder REST API.

The wrapper is intentionally stateless: it discovers the EIKON API through the
handshake file written by eikon-rest-server.logic-script and proxies typed tool
calls over loopback HTTP.
"""

from __future__ import annotations

import json
import logging
import re
import sys
from importlib.resources import files
from typing import Annotated, Any, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field

from .client import EikonApiError, EikonClient, encode_scope, quote_id

READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
MUTATING = ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=False,
    idempotentHint=False,
    openWorldHint=False,
)
DESTRUCTIVE = ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=True,
    idempotentHint=True,
    openWorldHint=False,
)
HISTORY_ACTION = ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=True,
    idempotentHint=False,
    openWorldHint=False,
)

mcp = MCPServer(
    "EIKON LogicBuilder",
    version="0.1.0",
    instructions=(
        "Operate on the control program currently open in EIKON LogicBuilder. "
        "Start with eikon_status. Use eikon_get_program/eikon_get_logic with "
        "include_properties=false for snapshots; fetch one microblock when you "
        "need its properties. Use eikon_get_selection to inspect the user's "
        "highlighted items and visible property-editor target. Use "
        "eikon_get_edit_order/eikon_set_edit_order/eikon_move_edit_order for "
        "Improved Edit Order data and ordering; use the edit-order groups tools "
        "for persisted group assignments. Use eikon_move_layout for coordinated "
        "multi-item layout changes. Use "
        "eikon_get_program_netlist for connectivity, "
        "labels, unresolved endpoints, and derived execution order. Microblocks "
        "execute sequentially once per scan in dependency order, not "
        "concurrently. Microblocks accept a unique id or reference name; "
        "wires and figures use reference name or list index. Most edits are "
        "one undo step, but edit-order and edit-order group updates are not "
        "recorded in EIKON's undo history. Use eikon_render_png to inspect "
        "visual state.\n\n"
        "Simulation runs a temporary compiled copy, not the control program. "
        "For deterministic tests use eikon_simulation_set_values followed by "
        "eikon_simulation_step. Continuous eikon_simulation_run values are "
        "live/transient; stop before changing values or stepping again. "
        "Simulation is pinned to the control program active at start: call "
        "eikon_simulation_end and start again after closing or switching "
        "programs. Simulation values are addressed by microblock reference "
        "name. eikon_simulation_run uses the intervals already configured, so "
        "call eikon_simulation_settings first if you need different timing.\n\n"
        "OCL programs are written to the 'ocl text' property. Use "
        "eikon_get_ocl_reference for syntax. OCL outputs update at EXITPROG and "
        "may require multiple simulation steps. The static microblock "
        "reference is a lookup aid; /v1/types is authoritative for the current "
        "license and control program. Placement/connection failures return 409 "
        "when a wire route or coordinate collides. Only the current LogicBuilder "
        "control program is exposed; controller execution, SiteBuilder/"
        "ViewBuilder operations, and EIKON app-level actions are out of scope. "
        "eikon_save may block while EIKON displays its save dialog. Use "
        "eikon_get_api_internals or eikon://api-internals for DTO schemas and "
        "the full behavioral contract."
    ),
    log_level="WARNING",
)

_client = EikonClient()

_REFERENCE_RESOURCE = files("eikon_mcp").joinpath("data/microblocks.json")
_REFERENCE = json.loads(_REFERENCE_RESOURCE.read_text(encoding="utf-8"))
_REFERENCE_ENTRIES: list[dict[str, Any]] = _REFERENCE["microblocks"]
_REFERENCE_BY_TYPE = {entry["type"].lower(): entry for entry in _REFERENCE_ENTRIES}
_REFERENCE_BY_NAME: dict[str, list[dict[str, Any]]] = {}
for _reference_entry in _REFERENCE_ENTRIES:
    _REFERENCE_BY_NAME.setdefault(_reference_entry["name"].lower(), []).append(
        _reference_entry
    )
_REFERENCE_MARKDOWN_RESOURCE = files("eikon_mcp").joinpath(
    "data/microblock-reference.md"
)
_OCL_MARKDOWN_RESOURCE = files("eikon_mcp").joinpath("data/ocl-reference.md")
_API_INTERNALS_RESOURCE = files("eikon_mcp").joinpath("data/api-internals.md")


def _tool_error(exc: EikonApiError) -> ToolError:
    message = str(exc)
    if exc.code:
        message += f"; code={exc.code}"
    if exc.details is not None:
        try:
            details = json.dumps(exc.details, ensure_ascii=False, default=str)
        except (TypeError, ValueError):
            details = str(exc.details)
        message += f"; details={details}"
    return ToolError(message)


def _json(method: str, path: str, body: Any = None) -> dict[str, Any]:
    try:
        return _client.json(method, path, json_body=body)
    except EikonApiError as exc:
        raise _tool_error(exc) from exc


def _png(path: str) -> bytes:
    try:
        return _client.png(path)
    except EikonApiError as exc:
        raise _tool_error(exc) from exc


def _text(path: str) -> str:
    try:
        return _client.text(path)
    except EikonApiError as exc:
        raise _tool_error(exc) from exc


def _scope(scope: str | None) -> str:
    return encode_scope(scope)


def _bool(value: bool) -> str:
    return "true" if value else "false"


def _scoped_path(path: str, scope: str | None) -> str:
    return f"{path}?scope={_scope(scope)}"


def _pagination_query(limit: int | None, offset: int, summary: bool) -> str:
    parts = []
    if limit is not None:
        parts.append(f"limit={int(limit)}")
    if offset:
        parts.append(f"offset={int(offset)}")
    if summary:
        parts.append(f"summary={_bool(summary)}")
    return "" if not parts else "&" + "&".join(parts)


def _edit_order_query(
    include_fields: bool,
    include_properties: bool,
    include_items: bool | None = None,
) -> str:
    parts = [
        f"includeFields={_bool(include_fields)}",
        f"includeProperties={_bool(include_properties)}",
    ]
    if include_items is not None:
        parts.append(f"includeItems={_bool(include_items)}")
    return "?" + "&".join(parts)


def _drop_none(value: dict[str, Any]) -> dict[str, Any]:
    return {key: item for key, item in value.items() if item is not None}


def _markdown_sections(markdown: str) -> list[tuple[str, int, str]]:
    sections: list[tuple[str, int, str]] = []
    current_title = "Introduction"
    current_level = 0
    current_lines: list[str] = []
    for line in markdown.splitlines():
        match = re.match(r"^(#{2,3})\s+(.*)$", line)
        if match:
            if current_lines:
                sections.append(
                    (current_title, current_level, "\n".join(current_lines).strip())
                )
            current_title = match.group(2).strip()
            current_level = len(match.group(1))
            current_lines = []
        else:
            current_lines.append(line)
    if current_lines:
        sections.append(
            (current_title, current_level, "\n".join(current_lines).strip())
        )
    return sections


def _markdown_lookup(
    markdown: str,
    *,
    query: str | None,
    full: bool,
    source: str,
    note: str,
) -> dict[str, Any]:
    if full:
        return {"source": source, "markdown": markdown}

    sections = _markdown_sections(markdown)
    headings = [title for title, _, _ in sections]
    if query is None or not query.strip():
        return {
            "source": source,
            "headings": headings,
            "note": note,
        }

    needle = query.strip().lower()
    for index, (title, level, content) in enumerate(sections):
        if needle in title.lower():
            parts = [content]
            for child_title, child_level, child_content in sections[index + 1:]:
                if child_level <= level:
                    break
                parts.append(
                    f"{'#' * child_level} {child_title}\n\n{child_content}"
                )
            return {
                "source": source,
                "title": title,
                "markdown": "\n\n".join(part for part in parts if part),
            }

    content_matches = [
        (title, content)
        for title, _, content in sections
        if needle in content.lower()
    ]
    if len(content_matches) == 1:
        title, content = content_matches[0]
        return {"source": source, "title": title, "markdown": content}
    if content_matches:
        return {
            "source": source,
            "query": query,
            "matches": [title for title, _ in content_matches],
            "headings": headings,
        }
    return {"source": source, "query": query, "matches": [], "headings": headings}


@mcp.resource(
    "eikon://microblock-reference",
    name="EIKON microblock reference",
    description=(
        "Generated Markdown reference for EIKON microblock type IDs and "
        "property names."
    ),
    mime_type="text/markdown",
)
def eikon_microblock_reference_resource() -> str:
    """Return the full generated microblock reference as Markdown."""
    return _REFERENCE_MARKDOWN_RESOURCE.read_text(encoding="utf-8")


@mcp.resource(
    "eikon://ocl-reference",
    name="EIKON OCL reference",
    description="EIKON Operator's Control Language syntax and function reference.",
    mime_type="text/markdown",
)
def eikon_ocl_reference_resource() -> str:
    """Return the full OCL language reference as Markdown."""
    return _OCL_MARKDOWN_RESOURCE.read_text(encoding="utf-8")


@mcp.tool(annotations=READ_ONLY)
def eikon_get_ocl_reference(
    query: Annotated[
        str | None,
        Field(
            description=(
                "Section to find, for example 'functions', 'operators', "
                "or 'IF...THEN'. Omit to list headings."
            )
        ),
    ] = None,
    full: Annotated[
        bool, Field(description="Return the entire OCL reference document.")
    ] = False,
) -> dict[str, Any]:
    """Look up OCL language documentation.

    The reference covers declaration terms, predefined symbols, system
    variables, special characters, functions, programming structures, and
    operators. It is also available as the eikon://ocl-reference resource.
    """
    return _markdown_lookup(
        _OCL_MARKDOWN_RESOURCE.read_text(encoding="utf-8"),
        query=query,
        full=full,
        source="EIKON 11.0.002 OCL help",
        note="Pass query=... for one section or full=true for the document.",
    )


@mcp.resource(
    "eikon://api-internals",
    name="EIKON API internals",
    description=(
        "Behavioral contract: DTO shapes, addressing, undo, simulation, "
        "errors, concurrency, and limitations."
    ),
    mime_type="text/markdown",
)
def eikon_api_internals_resource() -> str:
    """Return the full API internals guide as Markdown."""
    return _API_INTERNALS_RESOURCE.read_text(encoding="utf-8")


@mcp.tool(annotations=READ_ONLY)
def eikon_get_api_internals(
    query: Annotated[
        str | None,
        Field(
            description=(
                "Section to find, for example 'undo', 'simulation', 'errors', "
                "or 'DTO'. Omit to list headings."
            )
        ),
    ] = None,
    full: Annotated[
        bool, Field(description="Return the entire API internals document.")
    ] = False,
) -> dict[str, Any]:
    """Look up EIKON API behavior and response shapes.

    Covers runtime lifetime, auth, addressing, DTO schemas, mutation/undo
    semantics, simulation state, image behavior, OCL, errors, concurrency, and
    known gaps. Also available as the eikon://api-internals resource.
    """
    return _markdown_lookup(
        _API_INTERNALS_RESOURCE.read_text(encoding="utf-8"),
        query=query,
        full=full,
        source="EIKON API internals",
        note="Pass query=... for one section or full=true for the document.",
    )


def _reference_item(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "typeId": entry["type"],
        "displayName": entry["name"],
        "type": entry["type"],
        "name": entry["name"],
        "propertyCount": len(entry["properties"]),
    }


@mcp.tool(annotations=READ_ONLY)
def eikon_get_microblock_reference(
    query: Annotated[
        str | None,
        Field(
            description=(
                "Type id (e.g. bbi), display name, or partial text. Omit to "
                "list all type ids and names."
            )
        ),
    ] = None,
    include_properties: Annotated[
        bool,
        Field(description="Include the full property-name list for an exact match."),
    ] = True,
    limit: Annotated[
        int, Field(description="Maximum partial matches to return.", ge=1, le=500)
    ] = 50,
    offset: Annotated[
        int, Field(description="Number of partial matches to skip.", ge=0)
    ] = 0,
) -> dict[str, Any]:
    """Look up EIKON microblock type ids, names, and valid property names.

    This is a static reference generated from EIKON 11.0.002's script-plugin
    microblock reference. /v1/types remains authoritative for the current
    program/license.
    """
    if query is None or not query.strip():
        items = [_reference_item(entry) for entry in _REFERENCE_ENTRIES]
        return {
            "count": len(items),
            "total": len(items),
            "truncated": False,
            "source": _REFERENCE.get("source"),
            "items": items,
            "microblocks": items,
        }

    needle = query.strip().lower()
    exact = _REFERENCE_BY_TYPE.get(needle)
    if exact is None:
        name_matches = _REFERENCE_BY_NAME.get(needle, [])
        if len(name_matches) == 1:
            exact = name_matches[0]
    if exact is not None:
        result: dict[str, Any] = {
            "typeId": exact["type"],
            "displayName": exact["name"],
            "type": exact["type"],
            "name": exact["name"],
            "propertyCount": len(exact["properties"]),
        }
        if include_properties:
            result["properties"] = exact["properties"]
        return result

    matches = []
    for entry in _REFERENCE_ENTRIES:
        haystacks = [entry["type"].lower(), entry["name"].lower()]
        haystacks.extend(prop.lower() for prop in entry["properties"])
        if any(needle in value for value in haystacks):
            matches.append(_reference_item(entry))
    if len(matches) == 1 and offset == 0:
        single = _REFERENCE_BY_TYPE[matches[0]["type"].lower()]
        result = {
            "typeId": single["type"],
            "displayName": single["name"],
            "type": single["type"],
            "name": single["name"],
            "propertyCount": len(single["properties"]),
        }
        if include_properties:
            result["properties"] = single["properties"]
        return result
    total = len(matches)
    page = matches[offset:offset + limit]
    return {
        "query": query,
        "count": len(page),
        "total": total,
        "offset": offset,
        "limit": limit,
        "truncated": offset + len(page) < total,
        "items": page,
        "matches": page,
    }


class LayoutMove(BaseModel):
    """One item position in a batch layout move."""

    kind: Literal["microblock", "figure", "label"]
    id: str | int
    x: int
    y: int


class Point(BaseModel):
    x: int
    y: int


class SimulationValueUpdate(BaseModel):
    """One simulated property value to apply to a microblock."""

    microblock: Annotated[
        str, Field(description="Microblock reference name.")
    ]
    property: Annotated[
        str,
        Field(
            description=(
                "External property name, for example 'default value' on a "
                "Binary Parameter."
            )
        ),
    ]
    value: Annotated[
        bool | int | float | str,
        Field(description="Sample value. Binary properties accept true/false."),
    ]


class FigureStyleFields(BaseModel):
    """Position and text-style fields shared by figure requests."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    x: int | None = None
    y: int | None = None
    text: str | None = None
    bold: bool | None = None
    italic: bool | None = None
    vertical: bool | None = None
    size: int | None = None
    foreground: str | list[int] | None = None
    background: str | list[int] | None = None


class FigureUpdate(FigureStyleFields):
    """Fields accepted by the figure update endpoint."""


class FigureSpec(FigureStyleFields):
    """A figure to append to the control program."""

    type: Literal[
        "text",
        "text-figure",
        "rectangle",
        "ellipse",
        "arc",
        "line",
        "polygon",
        "image",
    ]
    width: int | None = None
    height: int | None = None
    radius: int | None = None
    start_angle: int | None = Field(default=None, alias="startAngle")
    end_angle: int | None = Field(default=None, alias="endAngle")
    points: list[Point] | None = None
    data: str | None = Field(
        default=None,
        description="Base64 image bytes, for type=image.",
    )
    name: str | None = None


@mcp.tool(annotations=READ_ONLY)
def eikon_status() -> dict[str, Any]:
    """Return EIKON/API status: active file, counts, undo/redo sizes, and mode."""
    return _json("GET", "/v1/status")


@mcp.tool(annotations=READ_ONLY)
def eikon_list_microblock_types(
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """List the microblock type ids that can be appended to the logic."""
    data = _json("GET", _scoped_path("/v1/types", scope))
    for item in data.get("types", []):
        reference = _REFERENCE_BY_TYPE.get(str(item.get("id", "")).lower())
        item["typeId"] = item.get("id")
        item["displayName"] = reference["name"] if reference is not None else item.get("id")
        if reference is not None:
            item["name"] = reference["name"]
            item["propertyCount"] = len(reference["properties"])
    data["items"] = data.get("types", [])
    return data


@mcp.tool(annotations=READ_ONLY)
def eikon_list_documents() -> dict[str, Any]:
    """List open control programs and identify the active document."""
    return _json("GET", "/v1/program/documents")


@mcp.tool(annotations=DESTRUCTIVE)
def eikon_open_program(
    path: Annotated[
        str,
        Field(description="Path to the control program to open."),
    ],
    save_current: Annotated[
        bool | None,
        Field(description="Save the current document before closing it; omit to save unless discarding."),
    ] = None,
    discard_current: Annotated[
        bool,
        Field(description="Close the current document without saving if modified."),
    ] = False,
    make_active: Annotated[
        bool,
        Field(description="Must be true; the API supports one active document."),
    ] = True,
) -> dict[str, Any]:
    """Open a control program, closing the existing active document first."""
    if save_current is True and discard_current:
        raise ToolError("save_current and discard_current cannot both be true")
    body: dict[str, Any] = {
        "path": path,
        "discardCurrent": discard_current,
        "makeActive": make_active,
    }
    if save_current is not None:
        body["saveCurrent"] = save_current
    return _json("POST", "/v1/program/open", body)


@mcp.tool(annotations=DESTRUCTIVE)
def eikon_close_program(
    save: Annotated[
        bool | None,
        Field(description="Save the active document before closing it; omit to save unless discarding."),
    ] = None,
    discard: Annotated[
        bool, Field(description="Discard modifications instead of saving.")
    ] = False,
) -> dict[str, Any]:
    """Close the active control program, leaving no active document."""
    if save is True and discard:
        raise ToolError("save and discard cannot both be true")
    body: dict[str, Any] = {"discard": discard}
    if save is not None:
        body["save"] = save
    return _json("POST", "/v1/program/close", body)


@mcp.tool(annotations=READ_ONLY)
def eikon_get_program(
    include_properties: Annotated[
        bool,
        Field(description="Include every microblock property (can be large)."),
    ] = False,
    limit: Annotated[
        int | None, Field(description="Maximum microblocks to return.", ge=1)
    ] = None,
    offset: Annotated[
        int, Field(description="Microblock offset for paging.", ge=0)
    ] = 0,
    summary: Annotated[
        bool, Field(description="Return counts/bounds only, without item arrays.")
    ] = False,
) -> dict[str, Any]:
    """Return the active control program: file, errors, logic items, and bounds."""
    return _json(
        "GET",
        f"/v1/program?includeProperties={_bool(include_properties)}"
        f"{_pagination_query(limit, offset, summary)}",
    )


@mcp.tool(annotations=READ_ONLY)
def eikon_get_selection(
    scope: Annotated[
        Literal["active", "root"],
        Field(description="Editor-visible active logic, or the root logic page."),
    ] = "active",
    include_properties: Annotated[
        bool,
        Field(description="Include every selected microblock property (can be large)."),
    ] = False,
) -> dict[str, Any]:
    """Return the current EIKON selection and property-editor target.

    Includes highlighted microblocks, wires, figures, and labels, union bounds,
    counts, and the visible property-editor target when detectable; otherwise
    falls back to the single focused item and marks the target inferred.
    """
    return _json(
        "GET",
        _scoped_path("/v1/selection", scope)
        + f"&includeProperties={_bool(include_properties)}",
    )


@mcp.tool(annotations=READ_ONLY)
def eikon_get_program_netlist(
    format: Annotated[
        Literal["json", "markdown", "ssa"],
        Field(description="json graph, compact Markdown, or one-scan pseudo-code."),
    ] = "json",
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
    include_properties: Annotated[
        bool,
        Field(description="Include every microblock property (can be large)."),
    ] = False,
    summary: Annotated[
        bool,
        Field(description="Return counts/execution order without nodes or nets."),
    ] = False,
) -> dict[str, Any]:
    """Return connectivity, labels, derived execution order, and unresolved endpoints.

    EIKON microblocks execute sequentially once per scan, in dependency order. The
    `ssa` format renders that single-scan view; it is not control-flow code.
    """
    if summary and format != "json":
        raise ToolError("summary requires format='json'")
    path = (
        f"/v1/program/netlist?format={format}&scope={_scope(scope)}"
        f"&includeProperties={_bool(include_properties)}"
        f"&summary={_bool(summary)}"
    )
    if format == "json":
        return _json("GET", path)
    return {"format": format, "content": _text(path)}


@mcp.tool(annotations=READ_ONLY)
def eikon_get_edit_order(
    include_fields: Annotated[
        bool, Field(description="Include Improved Edit Order field values.")
    ] = True,
    include_properties: Annotated[
        bool,
        Field(description="Include every microblock property (can be large)."),
    ] = False,
    include_items: Annotated[
        bool,
        Field(
            description=(
                "Include full per-microblock order objects. Set false for a compact "
                "count/ids/referenceNames response."
            )
        ),
    ] = True,
) -> dict[str, Any]:
    """Return the root control program's edit order and Improved Edit Order fields."""
    return _json(
        "GET",
        "/v1/program/edit-order"
        + _edit_order_query(include_fields, include_properties, include_items),
    )


@mcp.tool(annotations=MUTATING)
def eikon_set_edit_order(
    order: Annotated[
        list[str | int | dict[str, Any]],
        Field(
            description=(
                "Complete edit order as microblock ids, reference names, or the "
                "objects returned by eikon_get_edit_order; every current "
                "microblock must appear exactly once."
            )
        ),
    ],
    include_fields: Annotated[
        bool, Field(description="Include Improved Edit Order field values in the response.")
    ] = True,
    include_properties: Annotated[
        bool,
        Field(description="Include every microblock property (can be large)."),
    ] = False,
) -> dict[str, Any]:
    """Replace the complete root edit order (not recorded in EIKON undo history)."""
    return _json(
        "PUT",
        "/v1/program/edit-order"
        + _edit_order_query(include_fields, include_properties),
        {"order": order},
    )


@mcp.tool(annotations=MUTATING)
def eikon_move_edit_order(
    microblock_id: Annotated[
        str | int, Field(description="Microblock unique id or reference name.")
    ],
    position: Annotated[
        int | None, Field(description="Zero-based destination position.")
    ] = None,
    direction: Annotated[
        Literal["up", "down", "top", "bottom"] | None,
        Field(description="Relative move; mutually exclusive with position."),
    ] = None,
    include_fields: Annotated[
        bool, Field(description="Include Improved Edit Order field values in the response.")
    ] = True,
    include_properties: Annotated[
        bool,
        Field(description="Include every microblock property (can be large)."),
    ] = False,
) -> dict[str, Any]:
    """Move one microblock within the root edit order (not recorded in EIKON undo history)."""
    if (position is None) == (direction is None):
        raise ToolError("Provide exactly one of position or direction")
    body = _drop_none(
        {
            "microblock": microblock_id,
            "position": position,
            "direction": direction,
        }
    )
    return _json(
        "POST",
        "/v1/program/edit-order/move"
        + _edit_order_query(include_fields, include_properties),
        body,
    )


@mcp.tool(annotations=READ_ONLY)
def eikon_get_edit_order_groups() -> dict[str, Any]:
    """Return persisted Improved Edit Order group assignments.

    Groups are stored in the control program's EditOrder data object as a
    group-name to microblock-UID mapping.
    """
    return _json("GET", "/v1/program/edit-order/groups")


@mcp.tool(annotations=MUTATING)
def eikon_set_edit_order_groups(
    groups: Annotated[
        dict[str, list[str | int]],
        Field(
            description=(
                "Group name to microblock ids/reference names. Each microblock may "
                "appear in at most one group."
            )
        ),
    ],
) -> dict[str, Any]:
    """Replace persisted Improved Edit Order groups (not recorded in EIKON undo history)."""
    return _json(
        "PUT",
        "/v1/program/edit-order/groups",
        {"groups": groups},
    )


@mcp.tool(annotations=READ_ONLY)
def eikon_get_logic(
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
    include_properties: Annotated[
        bool,
        Field(description="Include every microblock property (can be large)."),
    ] = False,
    limit: Annotated[
        int | None, Field(description="Maximum microblocks to return.", ge=1)
    ] = None,
    offset: Annotated[
        int, Field(description="Microblock offset for paging.", ge=0)
    ] = 0,
    summary: Annotated[
        bool, Field(description="Return counts/bounds only, without item arrays.")
    ] = False,
) -> dict[str, Any]:
    """Return microblocks, wires, figures, and labels for a logic block."""
    return _json(
        "GET",
        _scoped_path("/v1/logic", scope)
        + f"&includeProperties={_bool(include_properties)}"
        + _pagination_query(limit, offset, summary),
    )


@mcp.tool(annotations=READ_ONLY)
def eikon_get_microblock(
    microblock_id: Annotated[
        str | int, Field(description="Microblock unique id or reference name.")
    ],
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Return one microblock with properties and input/output receptacles."""
    return _json(
        "GET",
        _scoped_path(f"/v1/microblocks/{quote_id(microblock_id)}", scope),
    )


@mcp.tool(annotations=READ_ONLY)
def eikon_get_wire(
    wire_id: Annotated[
        str | int, Field(description="Wire reference name or list index.")
    ],
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Return one wire with its routed points and bounds."""
    return _json(
        "GET",
        _scoped_path(f"/v1/wires/{quote_id(wire_id)}", scope),
    )


@mcp.tool(annotations=READ_ONLY)
def eikon_get_figure(
    figure_id: Annotated[
        str | int, Field(description="Figure reference name or list index.")
    ],
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Return one figure with its text/style/color fields and bounds."""
    return _json(
        "GET",
        _scoped_path(f"/v1/figures/{quote_id(figure_id)}", scope),
    )


@mcp.tool(annotations=READ_ONLY)
def eikon_get_label(
    label_id: Annotated[
        str | int, Field(description="Label reference name, display name, or list index.")
    ],
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Return one label with its name, connection direction, and bounds."""
    return _json(
        "GET",
        _scoped_path(f"/v1/labels/{quote_id(label_id)}", scope),
    )


@mcp.tool(annotations=MUTATING)
def eikon_move_layout(
    moves: Annotated[
        list[LayoutMove],
        Field(description="Items to move in one action; labels are staged automatically."),
    ],
    stage_labels: Annotated[
        bool, Field(description="Stage labels away from blocks before moving blocks.")
    ] = True,
    reroute_wires: Annotated[
        bool, Field(description="Reroute wires attached to moved microblocks.")
    ] = True,
) -> dict[str, Any]:
    """Move several microblocks/figures/labels in one layout transaction."""
    if not moves:
        raise ToolError("Provide at least one layout move")
    return _json(
        "POST",
        "/v1/layout/move",
        {
            "moves": [move.model_dump() for move in moves],
            "stageLabels": stage_labels,
            "rerouteWires": reroute_wires,
        },
    )


@mcp.tool(annotations=MUTATING)
def eikon_add_microblock(
    type: Annotated[str, Field(description="Microblock type id, e.g. bbi or bbo.")],
    x: Annotated[int | None, Field(description="Optional x coordinate.")] = None,
    y: Annotated[int | None, Field(description="Optional y coordinate.")] = None,
    reference_name: Annotated[
        str | None,
        Field(description="Reference name; overrides properties['reference name']."),
    ] = None,
    properties: Annotated[
        dict[str, Any] | None,
        Field(description="Property name to value map, e.g. {'reference name': 'oat'}."),
    ] = None,
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Append a microblock, optionally place it, and set properties in one undo step."""
    merged_properties = dict(properties or {})
    if reference_name is not None:
        merged_properties = {
            key: value
            for key, value in merged_properties.items()
            if str(key).strip().lower() != "reference name"
        }
        merged_properties["reference name"] = reference_name
    body = _drop_none(
        {
            "type": type,
            "x": x,
            "y": y,
            "properties": merged_properties or None,
        }
    )
    return _json("POST", _scoped_path("/v1/microblocks", scope), body)


@mcp.tool(annotations=MUTATING)
def eikon_update_microblock(
    microblock_id: Annotated[str | int, Field(description="Unique id or reference name.")],
    reference_name: Annotated[
        str | None,
        Field(
            description=(
                "New reference name, if renaming; overrides "
                "properties['reference name']."
            )
        ),
    ] = None,
    x: Annotated[int | None, Field(description="New x coordinate.")] = None,
    y: Annotated[int | None, Field(description="New y coordinate.")] = None,
    properties: Annotated[
        dict[str, Any] | None, Field(description="Property name to value map.")
    ] = None,
    reroute_wires: Annotated[
        bool,
        Field(
            description=(
                "Reconnect and reroute attached wires after moving. Default true; "
                "set false to move the block and leave wire geometry untouched."
            )
        ),
    ] = True,
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Rename, move, or change properties on one microblock."""
    if reference_name is None and x is None and y is None and not properties:
        raise ToolError("Provide at least one field to update")
    merged_properties = properties
    if reference_name is not None and properties:
        merged_properties = {
            key: value
            for key, value in properties.items()
            if str(key).strip().lower() != "reference name"
        }
    body = _drop_none(
        {
            "referenceName": reference_name,
            "x": x,
            "y": y,
            "properties": merged_properties or None,
            "rerouteWires": reroute_wires,
        }
    )
    return _json(
        "PATCH",
        _scoped_path(f"/v1/microblocks/{quote_id(microblock_id)}", scope),
        body,
    )


@mcp.tool(annotations=DESTRUCTIVE)
def eikon_delete_microblock(
    microblock_id: Annotated[str | int, Field(description="Unique id or reference name.")],
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Delete one microblock.

    EIKON removes the block's connections, but attached wires may remain as
    dangling wires; inspect and delete them separately if needed.
    """
    return _json(
        "DELETE",
        _scoped_path(f"/v1/microblocks/{quote_id(microblock_id)}", scope),
    )


@mcp.tool(annotations=MUTATING)
def eikon_connect(
    from_microblock: Annotated[
        str | int, Field(description="Source microblock id or reference name.")
    ],
    from_receptacle: Annotated[
        str | int, Field(description="Source receptacle name or index.")
    ],
    to_microblock: Annotated[
        str | int, Field(description="Destination microblock id or reference name.")
    ],
    to_receptacle: Annotated[
        str | int, Field(description="Destination receptacle name or index.")
    ],
    wire_type: Annotated[
        Literal["binary", "analog"] | None,
        Field(description="Optional explicit wire type; defaults to the receptacle type."),
    ] = None,
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Append and route a wire between an output and an input receptacle."""
    body = {
        "from": {"microblock": from_microblock, "receptacle": from_receptacle},
        "to": {"microblock": to_microblock, "receptacle": to_receptacle},
    }
    if wire_type:
        body["wireType"] = wire_type
    return _json("POST", _scoped_path("/v1/wires", scope), body)


@mcp.tool(annotations=DESTRUCTIVE)
def eikon_delete_wire(
    wire_id: Annotated[str | int, Field(description="Wire reference name or list index.")],
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Delete one wire."""
    return _json(
        "DELETE",
        _scoped_path(f"/v1/wires/{quote_id(wire_id)}", scope),
    )


@mcp.tool(annotations=MUTATING)
def eikon_add_figure(
    figure: FigureSpec,
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Append a text, shape, or image figure to the logic."""
    body = figure.model_dump(by_alias=True, exclude_none=True)
    return _json("POST", _scoped_path("/v1/figures", scope), body)


@mcp.tool(annotations=MUTATING)
def eikon_update_figure(
    figure_id: Annotated[str | int, Field(description="Figure reference name or list index.")],
    updates: Annotated[
        FigureUpdate,
        Field(
            description=(
                "Fields to update: x, y, text, bold, italic, vertical, size, "
                "foreground, background."
            )
        ),
    ],
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Update position, text, or colors on one figure."""
    body = updates.model_dump(by_alias=True, exclude_none=True)
    if not body:
        raise ToolError("Provide at least one field to update")
    return _json(
        "PATCH",
        _scoped_path(f"/v1/figures/{quote_id(figure_id)}", scope),
        body,
    )


@mcp.tool(annotations=DESTRUCTIVE)
def eikon_delete_figure(
    figure_id: Annotated[str | int, Field(description="Figure reference name or list index.")],
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Delete one figure."""
    return _json(
        "DELETE",
        _scoped_path(f"/v1/figures/{quote_id(figure_id)}", scope),
    )


@mcp.tool(annotations=MUTATING)
def eikon_add_label(
    name: Annotated[str, Field(description="Label text.")],
    x: Annotated[int | None, Field(description="Optional x coordinate.")] = None,
    y: Annotated[int | None, Field(description="Optional y coordinate.")] = None,
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Append a label to the logic."""
    body = _drop_none({"name": name, "x": x, "y": y})
    return _json("POST", _scoped_path("/v1/labels", scope), body)


@mcp.tool(annotations=MUTATING)
def eikon_import_symbol(
    path: Annotated[
        str,
        Field(description="Path to a .logicsymbol file visible to the EIKON process."),
    ],
    x: Annotated[int | None, Field(description="Optional x coordinate.")] = None,
    y: Annotated[int | None, Field(description="Optional y coordinate.")] = None,
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Import a .logicsymbol into the current logic, optionally placing it."""
    body = _drop_none({"path": path, "x": x, "y": y})
    return _json("POST", _scoped_path("/v1/symbols", scope), body)


@mcp.tool(annotations=MUTATING)
def eikon_update_label(
    label_id: Annotated[str | int, Field(description="Label reference name or display name.")],
    name: Annotated[str | None, Field(description="New label text.")] = None,
    x: Annotated[int | None, Field(description="New x coordinate.")] = None,
    y: Annotated[int | None, Field(description="New y coordinate.")] = None,
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Rename or move one label."""
    if name is None and x is None and y is None:
        raise ToolError("Provide at least one field to update")
    body = _drop_none({"name": name, "x": x, "y": y})
    return _json(
        "PATCH",
        _scoped_path(f"/v1/labels/{quote_id(label_id)}", scope),
        body,
    )


@mcp.tool(annotations=DESTRUCTIVE)
def eikon_delete_label(
    label_id: Annotated[str | int, Field(description="Label reference name or display name.")],
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
) -> dict[str, Any]:
    """Delete one label."""
    return _json(
        "DELETE",
        _scoped_path(f"/v1/labels/{quote_id(label_id)}", scope),
    )


@mcp.tool(annotations=READ_ONLY)
def eikon_render_png(
    scope: Annotated[
        Literal["root", "active"], Field(description="root or active logic block")
    ] = "root",
    crop: Annotated[bool, Field(description="Crop to the content bounds.")] = True,
    transparent: Annotated[
        bool, Field(description="Use a transparent background.")
    ] = True,
    background: Annotated[
        Literal["transparent", "white", "black"] | None,
        Field(
            description=(
                "Background; when supplied it overrides transparent. Omit to use "
                "transparent for transparent=true or white for transparent=false."
            )
        ),
    ] = None,
    max_width: Annotated[int | None, Field(description="Maximum output width.")] = None,
    max_height: Annotated[
        int | None, Field(description="Maximum output height.")
    ] = None,
    max_pixels: Annotated[
        int | None, Field(description="Maximum output pixel count.")
    ] = None,
    padding: Annotated[int | None, Field(description="Crop padding in pixels.")] = None,
) -> Image:
    """Render the current logic to a PNG image for visual inspection."""
    params = [
        f"scope={_scope(scope)}",
        f"crop={_bool(crop)}",
        f"transparent={_bool(transparent)}",
    ]
    if background is not None:
        params.append(f"background={background}")
    if max_width is not None:
        params.append(f"maxWidth={int(max_width)}")
    if max_height is not None:
        params.append(f"maxHeight={int(max_height)}")
    if max_pixels is not None:
        params.append(f"maxPixels={int(max_pixels)}")
    if padding is not None:
        params.append(f"padding={int(padding)}")
    data = _png(f"/v1/image?{'&'.join(params)}")
    return Image(data=data, format="png")


@mcp.tool(annotations=DESTRUCTIVE)
def eikon_save(
    path: Annotated[
        str | None,
        Field(description="Optional save-as path; omit to save the current file."),
    ] = None,
) -> dict[str, Any]:
    """Save the control program, optionally to a new path."""
    body = {} if path is None else {"path": path}
    return _json("POST", "/v1/save", body)


@mcp.tool(annotations=READ_ONLY)
def eikon_validate() -> dict[str, Any]:
    """Run EIKON control-program validation and return errors/warnings."""
    return _json("GET", "/v1/errors")


@mcp.tool(annotations=READ_ONLY)
def eikon_simulation_status() -> dict[str, Any]:
    """Return simulation state, simulated time, and current output values."""
    return _json("GET", "/v1/simulation")


@mcp.tool(annotations=MUTATING)
def eikon_simulation_start(
    step_every_ms: Annotated[
        int, Field(description="Real-time milliseconds between automatic steps.")
    ] = 1000,
    one_step_ms: Annotated[
        int, Field(description="Simulated milliseconds advanced per step.")
    ] = 60000,
    communications_ok: Annotated[
        bool, Field(description="Simulate normal (true) or lost (false) communications.")
    ] = True,
    start_time: Annotated[
        str | None,
        Field(description="Optional ISO-8601 start time, e.g. 2026-01-01T08:00:00Z."),
    ] = None,
    start_time_millis: Annotated[
        int | None,
        Field(description="Optional start time as epoch milliseconds."),
    ] = None,
    auto_start: Annotated[
        bool, Field(description="Run continuously immediately after initialization.")
    ] = False,
) -> dict[str, Any]:
    """Compile the control program into EIKON's simulator and initialize it.

    This does not modify the control program. Set sample values with
    eikon_simulation_set_values, then call eikon_simulation_step or
    eikon_simulation_run.
    """
    body: dict[str, Any] = {
        "stepEveryMs": step_every_ms,
        "oneStepMs": one_step_ms,
        "communicationsOk": communications_ok,
        "autoStart": auto_start,
    }
    if start_time is not None and start_time_millis is not None:
        raise ToolError("Provide only one of start_time or start_time_millis")
    if start_time is not None:
        body["startTime"] = start_time
    if start_time_millis is not None:
        body["startTimeMillis"] = start_time_millis
    return _json("POST", "/v1/simulation/start", body)


@mcp.tool(annotations=MUTATING)
def eikon_simulation_set_values(
    values: Annotated[
        list[SimulationValueUpdate],
        Field(description="Sample values to apply before stepping the simulation."),
    ],
) -> dict[str, Any]:
    """Set one or more sample property values in the running simulation.

    Example: [{"microblock": "sim_parb", "property": "default value",
    "value": true}]. Binary values must be true/false; numeric values are
    passed as strings to EIKON.
    """
    if not values:
        raise ToolError("Provide at least one simulation value update")
    return _json(
        "POST",
        "/v1/simulation/values",
        {"values": [value.model_dump() for value in values]},
    )


@mcp.tool(annotations=MUTATING)
def eikon_simulation_step() -> dict[str, Any]:
    """Execute exactly one simulation step and return current output values."""
    return _json("POST", "/v1/simulation/step", {})


@mcp.tool(annotations=MUTATING)
def eikon_simulation_run() -> dict[str, Any]:
    """Start continuous simulation using the configured step intervals."""
    return _json("POST", "/v1/simulation/run", {})


@mcp.tool(annotations=MUTATING)
def eikon_simulation_stop() -> dict[str, Any]:
    """Pause continuous simulation while keeping its current state."""
    return _json("POST", "/v1/simulation/stop", {})


@mcp.tool(annotations=MUTATING)
def eikon_simulation_end() -> dict[str, Any]:
    """Stop and dispose the simulator, deleting its temporary compiled file."""
    return _json("POST", "/v1/simulation/end", {})


@mcp.tool(annotations=MUTATING)
def eikon_simulation_settings(
    step_every_ms: Annotated[
        int | None,
        Field(description="Real-time milliseconds between automatic steps; omit to keep current."),
    ] = None,
    one_step_ms: Annotated[
        int | None,
        Field(description="Simulated milliseconds advanced per step; omit to keep current."),
    ] = None,
    communications_ok: Annotated[
        bool | None,
        Field(
            description="Simulate normal (true) or lost (false) communications; omit to keep current."
        ),
    ] = None,
    start_time: Annotated[
        str | None,
        Field(
            description=(
                "Optional ISO-8601 simulation start time, e.g. "
                "2026-01-01T08:00:00Z; omit to keep current."
            )
        ),
    ] = None,
    start_time_millis: Annotated[
        int | None,
        Field(description="Optional simulation start time as epoch milliseconds; omit to keep current."),
    ] = None,
) -> dict[str, Any]:
    """Change only the supplied simulation settings."""
    if (
        step_every_ms is None
        and one_step_ms is None
        and communications_ok is None
        and start_time is None
        and start_time_millis is None
    ):
        raise ToolError("Provide at least one simulation setting")
    if start_time is not None and start_time_millis is not None:
        raise ToolError("Provide only one of start_time or start_time_millis")
    return _json(
        "POST",
        "/v1/simulation/settings",
        _drop_none(
            {
                "stepEveryMs": step_every_ms,
                "oneStepMs": one_step_ms,
                "communicationsOk": communications_ok,
                "startTime": start_time,
                "startTimeMillis": start_time_millis,
            }
        ),
    )


@mcp.tool(annotations=HISTORY_ACTION)
def eikon_undo() -> dict[str, Any]:
    """Undo the last EIKON action, including one made through this API."""
    return _json("POST", "/v1/undo")


@mcp.tool(annotations=HISTORY_ACTION)
def eikon_redo() -> dict[str, Any]:
    """Redo the last undone EIKON action."""
    return _json("POST", "/v1/redo")


def main() -> None:
    logging.basicConfig(
        stream=sys.stderr,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    mcp.run()


if __name__ == "__main__":
    main()
