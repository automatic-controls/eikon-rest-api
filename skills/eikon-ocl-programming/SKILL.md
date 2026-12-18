---
name: eikon-ocl-programming
description: "Use when writing, editing, or debugging Operator's Control Language (OCL) code stored in an EIKON microblock's 'ocl text' property through the EIKON MCP server."
---

# EIKON OCL Programming

OCL code lives in the `ocl text` property of a supporting microblock. Use the OCL reference and the simulator to verify behavior.

## 1. Find the target and confirm the property

1. Use `eikon_get_logic` / `eikon_get_microblock` to find the OCL microblock and its reference name.
2. Check `eikon_get_microblock_properties(microblock_id)` or `eikon_get_microblock_type_properties(type_id)` to confirm `ocl text` exists and to read its current value and metadata.
3. Use `eikon_get_microblock_reference` if you need to confirm a type id or property spelling. `/v1/types` data via `eikon_list_microblock_types` is authoritative for the current program.

## 2. Read the OCL reference before writing

- Call `eikon_get_ocl_reference(query=...)` for sections such as declarations, predefined symbols, system variables, functions, programming structures, or operators. Omit `query` to list headings; use `full=true` only when needed.
- The full Markdown is also available as `eikon://ocl-reference`.
- In EIKON 11.0.002, quoted descriptions after `AINPUT`/`AOUTPUT` can be parsed as extra declaration names. Prefer comma-separated declaration names and set descriptions separately.
- Keep code compatible with the installed EIKON/OCL version; avoid inventing syntax not present in the reference.

## 3. Edit OCL safely

- Set the property with `eikon_update_microblock(microblock_id=..., properties={"ocl text": "..."})`, or use `eikon_bulk_update_properties` when updating multiple properties or microblocks.
- Read the returned microblock to confirm the property value was stored as intended.
- If the property does not exist on the type, stop and choose an appropriate OCL-capable microblock rather than forcing an unknown property.
- Non-trivial OCL edits can be reverted with `eikon_undo` (the update is a normal model mutation); verify the undo result before depending on it.

## 4. Validate and test with simulation

1. Run `eikon_validate` and inspect errors/warnings.
2. Start a simulator with `eikon_simulation_start` (prefer `auto_start=false` for deterministic tests). Simulation compiles the current active program into a temporary copy.
3. Set sample inputs with `eikon_simulation_set_values` using **microblock reference names** (not unique ids). Check the property name for each type—for example, a Binary Parameter uses `default value`, while a Binary Input uses `simulation value`. Binary values must be `true`/`false`.
4. Call `eikon_simulation_step` for one deterministic step and inspect `eikon_simulation_status`. OCL outputs update at `EXITPROG` and may require multiple steps to settle; step again rather than assuming one step is enough.
5. For live timing tests use `eikon_simulation_run`; stop continuous execution with `eikon_simulation_stop` before setting values or stepping manually.
6. Call `eikon_simulation_end` when finished. Simulation is pinned to the program active at start; end it before closing or switching programs, then start again after changes.

## 5. Debugging checklist

- If simulation compilation fails, re-read the OCL text and compare declarations, types, and operators with `eikon_get_ocl_reference`.
- If outputs do not change, confirm the input property name and value, verify the block is in the compiled scope, and step through `EXITPROG`.
- If a run misbehaves, check `eikon_get_program_netlist` and `eikon_get_logic` for unexpected connections or missing blocks.
- End the simulator before continuing with other edits.
