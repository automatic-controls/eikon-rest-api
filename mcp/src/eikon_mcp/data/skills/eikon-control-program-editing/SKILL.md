---
name: eikon-control-program-editing
description: "Use when inspecting, editing, validating, or saving the control program open in EIKON LogicBuilder through the EIKON MCP server. Covers lifecycle safety, discovery, scopes, addressing, mutations, verification, and recovery."
---

# EIKON Control Program Editing

Use this workflow for general control-program work. Use the specialized skills for OCL, wiring/layout, search/replace, simulation, and program configuration.

## 1. Check state before editing

1. Call `eikon_status`. Check `mode`, `activeControlProgram`, `file`, `modified`, `locked`, `counts`, undo/redo sizes, `eikonVersion`, and `capabilities` (for version-dependent features).
   - A locked program rejects mutations with `409 control_program_locked`. Permission and unlock editing are not exposed.
   - A `504` timeout cancels an unstarted queued action, but an action already running may still complete; re-read status before retrying.
2. Ensure the intended document is active. Use `eikon_list_documents` to see open documents.
   - `eikon_open_program`, `eikon_close_program`, and `eikon_new_program` save a modified document by default.
   - Pass `discard_current=true` to `eikon_open_program`/`eikon_new_program`, or `discard=true` to `eikon_close_program`, only when the user explicitly accepts losing changes. Passing both save and discard as false for an unsaved document returns `409 unsaved_document`.
3. Read before writing:
   - `eikon_get_program(summary=true)` for counts, bounds, and `errorCount`; use `summary=false` with `include_properties=false` when you need item ids or validation error details.
   - `eikon_get_logic(scope=..., summary=true)` for counts and bounds; use `include_properties=false` with `limit`/`offset` when paging through items on large programs.
   - `eikon_get_selection` to inspect highlighted items and the visible property-editor target.
   - `eikon_get_program_netlist` for wiring, labels, unresolved endpoints, and derived execution order.
4. Look up types and properties:
   - `eikon_list_microblock_types(scope=...)` is authoritative for the current license and control program.
   - `eikon_get_microblock_reference` is a static lookup aid.
   - `eikon_get_microblock_type_properties` and `eikon_get_microblock_properties` return live property metadata and values.

## 2. Address items correctly

- Microblocks: unique id or reference name.
- Wires and figures: reference name or list index.
- Labels: reference name, display name, or list index.
- Scopes:
  - `root`: the active control program's root logic (the default for most tools).
  - `active`: whichever logic is visible in EIKON; selection tools default to `active`.
  - `root/<custom-ref>[/<embedded-ref>...]`: nested custom-microblock inner logic.
- For custom logic, use `eikon_get_inner_logic`; after editing inner logic, call `eikon_refresh_microblock` so the outer block shape and receptacles update.
- Use `eikon_get_edit_order` / `eikon_move_edit_order` / `eikon_set_edit_order` for the control program's edit order. `eikon_set_edit_order` requires every current microblock exactly once. Edit-order changes are not recorded in EIKON's undo history.
- Use `eikon_get_edit_order_groups` / `eikon_set_edit_order_groups` for persisted Improved Edit Order group assignments. The underlying `EditOrder` program data blob is reserved for these tools.

## 3. Apply the smallest useful change

- Prefer a targeted mutation tool for one item. Use `eikon_bulk_update_properties(..., atomic=true)` for multiple property edits and include `expected_value` when guarding against concurrent changes.
- Use `eikon_move_layout` for coordinated multi-item moves. It stages labels away from blocks and reroutes wires by default; pass `stage_labels=false` or `reroute_wires=false` only deliberately.
- Use `eikon_find` / `eikon_replace` for text-wide changes; preview first with the default `apply=false`.
- Placement and wire-route collisions return `409`. Read `code` and `details`, re-read geometry, and choose another position or route.
- A failed multi-step operation may roll back partially; re-read affected items rather than assuming the previous response is still accurate.

## 4. Verify and finish

1. Re-read changed items with `eikon_get_logic` or the matching item-specific read tool.
2. Run `eikon_validate`; inspect every entry and its `severity` (Fatal or Warning). `eikon_get_program` with `summary=false` also reports validation errors.
3. Save only when appropriate: `eikon_save(path=...)` saves as a new file; omitting `path` saves the current file. Saving may block while EIKON displays a save dialog. Configured `allowedRoots` can reject paths.
4. Undo behavior:
   - Most model mutations create one undo step; use `eikon_undo` / `eikon_redo`.
   - Edit-order, edit-order-group, figure-order, direct figure-geometry updates, and some program metadata/data operations are not uniformly recorded in EIKON's undo history. Capture current values or verify before relying on undo.

## Guardrails

- Only the currently open LogicBuilder control program is exposed; controller execution/download, SiteBuilder, ViewBuilder, EquipmentBuilder, and EIKON window actions are out of scope.
- Do not discard unsaved work without explicit user intent.
- Deleting a microblock removes its pin connections but can leave attached wires as dangling wires. Inspect the logic and delete unwanted wires separately.
- `suppress_logic_page` requires EIKON's permissions marker and may return `409 permissions_unavailable`. Do not promise permission/lock editing.
- For DTOs, error codes, and exact semantics, use `eikon_get_api_internals` or the `eikon://api-internals` resource.
