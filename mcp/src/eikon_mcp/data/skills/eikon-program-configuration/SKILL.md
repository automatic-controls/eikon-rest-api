---
name: eikon-program-configuration
description: "Use when configuring EIKON control-program metadata and non-layout settings: program settings/new, data blobs, general properties, translations, protocol mappings, RNET menus, graphic properties, certification groups, and selection."
---

# EIKON Program Configuration

Use these workflows for metadata and configuration. Inspect current values first, validate, and re-read after writes. Some metadata operations have uneven undo coverage; capture current values before destructive changes.

## Program settings and new programs

- Read with `eikon_get_program_settings`. Update with `eikon_update_program_settings`: description, alternate icon, equipment classification, execution rate, metric, unitary naming, or `suppress_logic_page`. Use `availableIcons`, `availableEquipmentClassifications`, and `permissions` from the getter when choosing valid values.
- `title` is read-only through the settings endpoint. `suppress_logic_page` requires EIKON's permissions marker and may return `409 permissions_unavailable`.
- `eikon_new_program` closes the active document and creates a new program. It saves a modified previous document by default; explicitly pass `save_current=false` and `discard_current=false` to get the `409 unsaved_document` guard when the previous document is modified. If setup fails, the API attempts to reopen the previous file; verify the active document afterward.
- `eikon_open_program` / `eikon_close_program` share the save/discard default behavior. Do not discard unsaved work without explicit user approval.

## Data, general properties, and translations

- Program data: `eikon_list_program_data`, `eikon_get_program_data`, `eikon_set_program_data`, `eikon_delete_program_data`. Data is base64 and non-empty. `EditOrder` is managed by the edit-order group tools; writes/deletes through the generic data endpoint return `400 reserved_data_name`.
- General properties: `eikon_get_general_properties`, `eikon_set_general_properties`, `eikon_delete_general_property`. Values are scalar strings; setting a key to `null` removes it. Keys must be non-empty, single-line, and at most 200 characters.
- Translations: `eikon_list_translations`, `eikon_get_translations`, `eikon_set_translations`, `eikon_delete_translations`. Locales use `fr`, `en-US`, `zh_Hans` style tags; setting a locale replaces its map. Keys cannot contain `=` or line breaks; values are scalar and line breaks are converted to spaces.

## Protocol mappings

- Program-level LON mapping: `eikon_get_program_protocol_mapping(option="program id"|"self doc string")` / `eikon_set_program_protocol_mapping`.
- Microblock mapping: `eikon_get_microblock_protocol_mapping` / `eikon_set_microblock_protocol_mapping` with `protocol="n2"|"modbus"|"lon"`; `index` selects a LON SNVT mapping. Use `properties` to read a subset; use live GET output or type/property metadata to choose valid property names.
- Missing protocol metadata or mappings returns `404 protocol_mapping_not_available`; unknown property names return `404 protocol_property_not_found`. Updates attempt rollback on failure.
- Scope applies to microblock mappings; use `root/<custom-ref>...` for nested logic.

## RNET menu order

- `eikon_get_rnet_menu_order` / `eikon_set_rnet_menu_order` edit the RNET sensor **display menu**, not execution order.
- `order`, when supplied, must be the complete ordered list of RNET-capable microblock ids/reference names.
- `screen_options` entries need `{microblock, screen, selected}`; screens are `home`, `info`, `diagnostics`, `maintenance`, and `alarm`. Include `display_name_key` when an option would otherwise be ambiguous.
- `show_first_value_for_10_seconds` is a separate boolean setting.

## Graphic properties

- Program-level: `eikon_get_program_graphic_properties` / `eikon_set_program_graphic_properties` (comments string or `null` to clear).
- Microblock-level: `eikon_get_microblock_graphic_properties` / `eikon_set_microblock_graphic_properties`. Select targets by `path`, `gql`, or `viewBuilderControl` and set `selected` and/or `comment`; missing selectors are rejected.
- Microblocks inside a custom multiblock have no editable graphic-property editor and return `409 graphic_properties_unavailable`. Re-read after updating; updates are validated before editor state is saved.

## Groups, certification, and selection

- `eikon_get_groups(scope=...)` lists regular and certified groups with members and regulations.
- `eikon_create_group(items, group_type="regular"|"certified", regulations=...)` groups explicit items; `eikon_ungroup(items, group_type="regular"|"certified"|"all")` removes intersecting groups; `eikon_update_certified_group(items, regulations)` replaces certification metadata on the single certified group intersecting `items`.
- Certified groups depend on the installed LogicBuilder runtime; check `capabilities.certifiedGroups` from `eikon_status` first. When unsupported, certified create/update and explicit `type: "certified"` ungroup return `501 certified_groups_unsupported`; regular groups still work.
- Overlapping groups return `409 overlapping_groups`; missing/ambiguous certified targets return `404 certified_group_not_found` / `409 multiple_certified_groups`. Verify with `eikon_get_groups`.
- `eikon_get_selection` / `eikon_set_selection` inspect and change the visible EIKON selection. `eikon_set_selection(items=[...])` highlights items; `clear=true` clears the selection and cannot be combined with non-empty `items`. Selection affects the user's editor and property-editor target; use it deliberately.

## Finish

Run `eikon_validate` and re-read modified metadata. Save with `eikon_save` only when requested. For exact field names, error codes, and rollback details, consult `eikon_get_api_internals` or `eikon://api-internals`.
