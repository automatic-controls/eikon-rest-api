---
name: eikon-search-replace-and-refactor
description: "Use when finding text or renaming and replacing values across an EIKON control program, including labels, text figures, and nested custom logic."
---

# EIKON Search, Replace, and Refactor

Use `eikon_find` / `eikon_replace` for multi-item text refactors. Prefer a targeted update tool when changing one known microblock, label, or figure.

## 1. Define the scope and search

- Scope syntax: `root` (default), `active`, or `root/<custom-ref>[/<embedded-ref>...]` for custom inner logic.
- `eikon_find` searches microblock property values, label names, and text-figure text. `include_nested=true` by default searches custom inner logic too; narrow with `include_microblocks`, `include_labels`, `include_text_figures`, and `include_nested`.
- Microblock reference names are searched through the synthetic property `reference name`.
- Use `regex=true` for Java regular expressions, `case_sensitive=true` for case-sensitive matching, and `whole_text=true` when only exact full-value matches should count.
- `limit` caps returned matches; `truncated=true` means more matches exist. Narrow the query or scope instead of assuming the result list is complete.

## 2. Preview before applying

`eikon_replace` previews by default (`apply=false`). Always inspect the preview first:

- `count` and `wouldChange` summarize the operation.
- `changes` lists each old/new value and target.
- `errors` reports validation failures such as duplicate reference names in a scope, invalid label names, and grouped-label rename restrictions.
- Invalid regular expressions or replacement strings return `400 invalid_regex` / `400 invalid_replacement`.

Use regex groups with Java syntax such as `$1`. Set `whole_text=true` for exact renames; otherwise a query can match substrings inside descriptions, labels, and property values.

## 3. Apply safely

1. Re-run `eikon_replace(..., apply=true)` only after the preview looks correct.
2. The server validates labels, reference-name uniqueness per scope, and grouped-label restrictions before mutating. Validation failures return `400 replace_validation_failed` with details and leave the program unchanged.
3. Runtime failures roll back applied changes; incomplete rollback returns `500 replace_rollback_failed`. Re-read the logic after any failure.
4. `eikon_replace` processes all matches (it does not take `limit`). Narrow with `include_*`, scope, or `whole_text` to keep the operation predictable.
5. For a single target:
   - Microblock reference rename: `eikon_update_microblock(reference_name=...)` is explicit and returns the updated block.
   - Label rename/position/direction: `eikon_update_label`; grouped labels return `409 label_rename_failed`.
   - Text figure: `eikon_update_figure`.
   Use `eikon_replace` when the change spans multiple items or nested logic.

## 4. Verify

- Run `eikon_find` again and inspect `count`/`matches`.
- Run `eikon_validate`, and use `eikon_get_logic` or `eikon_get_program_netlist` when reference names or label names affect connectivity.
- If a replacement changed a reference name used by labels or documentation, check `eikon_get_program_netlist` for unresolved endpoints.
- A successful replace is a model mutation, but verify undo behavior with `eikon_undo`/`eikon_redo` before relying on it; metadata and ordering operations have uneven undo coverage.
