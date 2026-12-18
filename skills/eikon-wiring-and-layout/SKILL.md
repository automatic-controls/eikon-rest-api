---
name: eikon-wiring-and-layout
description: "Use when adding, wiring, moving, labeling, styling, or visually inspecting control logic in EIKON LogicBuilder through the EIKON MCP server."
---

# EIKON Wiring and Layout

Use this skill for block placement, connections, layout moves, wires, labels, figures, and visual verification.

## 1. Inspect the logic first

- `eikon_get_logic(scope=..., summary=true)` gives item counts and bounds; use `include_properties=false` with `limit`/`offset` to page through item ids and items on large pages.
- `eikon_list_microblock_types(scope=...)` is authoritative for the current license and program. Use `eikon_get_microblock_reference` only as a lookup aid, and `eikon_get_microblock_type_properties` for property metadata.
- `eikon_get_program_netlist` (JSON, Markdown, or `ssa`; scoped; optional `summary=true` for JSON only) reports connectivity, labels, unresolved endpoints, and derived execution order. The execution order is EIKON's dependency-derived sequential once-per-scan view, not concurrent execution.
- `eikon_render_png(scope=..., crop=true)` returns an image for visual inspection. Use it to confirm visual layout after complex moves or style edits.

## 2. Add and connect blocks

1. Add a block with `eikon_add_microblock(type=..., x=..., y=..., reference_name=..., properties=...)`. The response includes the new microblock and its input/output receptacles.
2. Use the returned receptacle `name` or `index` values. If a numeric receptacle is ambiguous, prefer the returned name.
3. Connect with `eikon_connect(from_microblock=..., from_receptacle=..., to_microblock=..., to_receptacle=...)`. `wire_type` defaults to the receptacle type.
4. Check the returned wire and verify with `eikon_get_wire` or `eikon_get_program_netlist`. Placement or routing failures return `409`; read `code`/`details` and choose another position or route.

## 3. Move and reroute

- Single block: `eikon_update_microblock(microblock_id, x=..., y=...)` reroutes attached wires by default (`reroute_wires=true`). Pass `reroute_wires=false` only for a deliberate raw move. Labels are not moved automatically.
- Multiple items: `eikon_move_layout(stage_labels=true, reroute_wires=true)` moves microblocks, figures, and labels together and stages labels away from blocks. It attempts rollback if a move fails; re-read the logic and re-render after a `409`.
- For a blocked route, inspect netlist/wire points, adjust block positions or wire points, and retry rather than assuming a failed move is complete.

## 4. Edit wires, labels, and figures

- Wires: `eikon_get_wire` returns routed points; `eikon_update_wire` requires the existing start/end points and horizontal/vertical segments. Invalid paths or endpoint changes are rejected.
- Labels: `eikon_add_label(name, x, y, input=...)`, `eikon_update_label`, `eikon_delete_label`. Labels act as net connectors when placed on a receptacle; grouped labels cannot be renamed (`409 label_rename_failed`).
- Figures: `eikon_add_figure` / `eikon_update_figure` / `eikon_delete_figure` cover text, rectangle, ellipse, arc, line, polygon, point, and image figures. Confirm fields with `eikon_get_figure` first; images use base64 `data`; shapes use dimensions/patterns; text uses text/style fields; arcs use radius/start/end angles; lines/polygons use points.
- Paint order: `eikon_get_figure_order` returns back-to-front order; `eikon_set_figure_order` accepts a complete order or one figure with action `front`, `forward`, `backward`, or `back`. Because order is back-to-front, `front` moves to the end and `back` to the start. Figure-order updates are not undoable.

## 5. Clean up and verify

1. Deleting a microblock removes its pin connections but may leave attached wires dangling. Inspect `eikon_get_program_netlist` and delete unwanted wires with `eikon_delete_wire` (or use `eikon_delete_logic_items` for a batch).
2. For symbols, `eikon_export_symbol` writes a `.logicsymbol` file (defaults to the whole scope; pass `selected_only=true` to export only the current selection) and `eikon_import_symbol` imports it. Symbol paths are subject to `allowedRoots` when configured. Check returned counts and cleanup on failure. `eikon_duplicate_logic` returns renamed items when names conflict.
3. Re-check connectivity with `eikon_get_program_netlist`, run `eikon_validate`, and optionally render PNG.
4. Save only when asked; see the control-program editing skill for save/discard and undo caveats.
