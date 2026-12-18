# EIKON API internals

This document describes the behavior an agent needs to use the API correctly
without requiring access to EIKON internals. It complements the endpoint
catalog and examples in the project README.

Validated against EIKON 9.0.002, 10.0.002, and 11.0.002 (LogicBuilder API
add-ons 1.10.0, 1.11.0, and 1.12.0), and the in-process script plugin.
Feature availability can depend on the installed LogicBuilder runtime.
`/v1/status` reports `eikonVersion` and `capabilities`; certified group
endpoints return `501 certified_groups_unsupported` when the runtime lacks
that support.

## 1. Runtime topology and lifetime

- The REST server runs **inside the EIKON JVM** as a `.logic-script`. It is not
  a separate service and has no access to a controller.
- The HTTP listener is bound to a loopback address (default `127.0.0.1`) and
  uses an ephemeral port by default. Discovery is through `handshake.json`.
- In normal EIKON UI mode, the script starts the server, prints the handshake
  path, and returns. The server's non-daemon threads keep running while EIKON
  stays open.
- In EIKON CLI mode (`EIKON.exe --script ...`), the process normally exits when
  the script returns. The default `"cliMode": "server"` makes the script block
  until `POST /v1/shutdown`; `"oneshot"` returns and lets EIKON save/exit.
- The API's lifetime equals the EIKON session. There is no Windows-service
  deployment path; use an interactive desktop/RDP session.
- One `handshake.json` is written per API home. Re-running the script in the
  same EIKON process stops the previous instance before binding the new one.
  Running servers in different EIKON processes still overwrites discovery;
  treat one active EIKON process per handshake as the supported case.

Default discovery and state directory:

```text
%LOCALAPPDATA%\EikonRestApi\
  handshake.json
  config.json
  audit.jsonl
  server.log
```

`EIKON_API_HOME` overrides the directory. The script creates `config.json` on
first run.

### Document lifecycle

Only one control program is active.

- `GET /v1/program/documents` lists open documents and marks the active one.
- `POST /v1/program/open` takes `{"path":"...","saveCurrent":true,"discardCurrent":false,"makeActive":true}`.
  Opening the already-active file is a no-op. Opening a different file saves
  the current document if it is modified (by default) and closes it. If the
  current document is modified and the request explicitly passes
  `saveCurrent=false` without `discardCurrent=true`, it returns
  `409 unsaved_document`. Paths must point to an existing file and, when
  `allowedRoots` is non-empty, must lie under one of those roots. If the new
  file cannot be opened, the server attempts to reopen the previous file.
- `POST /v1/program/close` takes `{"save":true}` or `{"discard":true}`. Omitting
  both saves a modified document by default and skips saving an unmodified one;
  an explicit `save=false, discard=false` on a modified document returns
  `409 unsaved_document`. The response reports `saved: true` only when a save
  actually ran. Validation and saving happen before the active simulation is
  ended and the document is closed; if EIKON refuses to remove the document,
  the endpoint returns `409 close_failed`.
- More than one already-open document causes `open` to return
  `409 multiple_documents_open`; close the extras before continuing.
- `POST /v1/program/open` and `close` verify that EIKON reduced the open-document
  count; a close vetoed by an EIKON observer returns `409 close_failed` instead
  of a false success.

## 2. Authentication and request rules

- Every endpoint except `GET /health` requires:

  ```http
  Authorization: Bearer <handshake.token>
  ```

- The server rejects:
  - non-loopback remote addresses (`403 loopback_only`)
  - browser `Origin` headers (`403 browser_origin_rejected`)
  - unexpected `Host` headers (`403 invalid_host`)
- JSON request bodies are limited to `maxBodyBytes` (default 1 MiB).
- JSON numbers are parsed without 64-bit wraparound; values outside an
  endpoint's integer range return `400 invalid_number`.
- Error bodies use:

  ```json
  {"error":{"code":"...","message":"...","details":null}}
  ```

  `details` may be non-null for validation/compiler failures.

- The token is generated per script execution and is not printed. Treat
  `handshake.json` as a secret; do not put the token in logs or prompts.

## 3. Addressing rules

### Scopes

Scoped read/mutation endpoints accept:

- `root`: the active control program's root logic.
- `active`: whichever logic block is currently visible in EIKON. This can be an
  inner custom microblock or imported symbol logic, not necessarily the root.
- `root/<custom-ref>[/<embedded-ref>...]`: a custom microblock's inner logic,
  recursively. Each path segment can be a microblock reference name or unique
  id; segments are matched case-insensitively. The target must be a custom
  microblock whose inner logic is editable; otherwise the server returns
  `400 not_custom_microblock` or `409 multiblock_not_editable`.

Default is `root`, except selection endpoints default to `active`. Nested
scopes are supported by logic, netlist, edit order, images, figures/order,
find/replace, microblock/type property, graphic-property, protocol-mapping,
group, symbol export, item mutation, selection, and other scoped endpoints.

### Path-encoded display names

Wire, figure, label, and microblock IDs are URL path segments. Percent-encode
reserved characters; the server decodes each captured segment exactly once.
This permits legal label display names containing `/`, `+`, or `%`.

### Microblocks

A microblock can be addressed by either:

- numeric `uniqueId` (stable for the object's lifetime), or
- `referenceName`.

A purely numeric id is resolved as a `uniqueId` first, then as a reference name.

Reference names are user-editable and can change. EIKON stores microblock
reference names in lower case and resolves them case-insensitively; re-resolve
an object by id or name on every request and do not cache wrapper objects.
Microblock reference names are 1-40 characters, cannot start with a digit,
contain only letters, digits, `_`, or `-`, and cannot be reserved names
(`program` or `cpmeta`).

### Wires, figures, labels

- Wire: `referenceName` (typically `wire001`), or numeric list index.
- Figure: `referenceName` (e.g. `text001`, `rectangle001`), or list index.
- Label: `referenceName`, display name, or list index. Display names are shared
  by connected labels.

List indexes are positional and can shift after add/delete. Prefer reference
names; use indexes only for immediate follow-up operations.

### Receptacles

A receptacle spec can be a receptacle name or an index. Names are the
definition's short names (often `8` for BBI/BBO); descriptions are the long
names. A JSON number is first matched against receptacle names, then treated as
an index if no name matches. For wiring, `from` prefers output receptacles and
`to` prefers input receptacles; the server falls back to the other direction so
reversed requests still work when the direction is unambiguous.

## 4. Response data shapes (DTOs)

### Status

```json
{
  "ok": true,
  "service": "eikon-rest-api",
  "apiVersion": "1.0",
  "serverVersion": "0.1.0",
  "eikonVersion": "11.0",
  "capabilities": {"certifiedGroups": true},
  "instanceId": "uuid",
  "pid": 1234,
  "host": "127.0.0.1",
  "port": 53210,
  "startedAt": "2026-01-01T12:00:00Z",
  "mode": "system",
  "activeControlProgram": true,
  "file": "C:\\path\\program.equipment",
  "metric": false,
  "modified": false,
  "counts": {"microblocks": 2, "wires": 1, "figures": 0, "labels": 0},
  "bounds": {"x": 40, "y": 40, "width": 361, "height": 18},
  "locked": false,
  "undoSize": 1,
  "redoSize": 0
}
```

`mode` is normally `system`. If the script runs without EIKON's LogicBuilder
extension API, it reports `binding-fallback` and control-program-only endpoints
may return `503`; `/v1/status` itself remains available in both modes. When no
control program is active, or in fallback mode without a bound logic,
`activeControlProgram` is `false`, `file`/`metric`/
`modified`/`locked`/`undoSize`/`redoSize` are `null`, `bounds` is `null`, and
counts are zero. `file` is `null` for an unsaved program. `counts` are for the
root logic. `eikonVersion` is the product version reported by EIKON (for
example `9.0`, `10.0`, `11.0`), and `capabilities` reports detected
version-dependent API support; `certifiedGroups` is `true` when the installed
LogicBuilder runtime exposes certified group support, and certified group
endpoints return `501 certified_groups_unsupported` when it is `false`.

### Program

```json
{
  "file": "C:\\path\\program.equipment",
  "metric": false,
  "modified": true,
  "locked": false,
  "undoSize": 3,
  "redoSize": 0,
  "errorCount": 0,
  "errors": [],
  "logic": { "...": "Logic" }
}
```

`file` is `null` for a new, unsaved program. `locked` comes from EIKON's
user-lock state; mutations on a locked program return
`409 control_program_locked`. Unless `summary=true` (which returns an empty
`errors` array while preserving `errorCount`), `errors` contains the same
error objects as `GET /v1/errors` (without the top-level `fatalOnly` and
`synchronous` metadata).

### Logic

```json
{
  "bounds": {"x": 0, "y": 0, "width": 400, "height": 200},
  "counts": {"microblocks": 0, "wires": 0, "figures": 0, "labels": 0},
  "pagination": {"limit": null, "offset": 0, "totalMicroblocks": 0, "returnedMicroblocks": 0, "hasMore": false},
  "microblocks": [],
  "wires": [],
  "figures": [],
  "labels": []
}
```

`limit`/`offset` page only `microblocks`; all wires/figures/labels are returned.
`summary=true` omits item arrays and returns counts, bounds, and pagination.

### Program netlist

`GET /v1/program/netlist` returns a derived connectivity graph:

```json
{
  "scope": "root",
  "counts": {"nodes": 472, "nets": 283, "wires": 377, "labels": 325, "unresolved": 0},
  "nodes": [{"id": "...", "referenceName": "...", "type": {}, "inputs": [], "outputs": []}],
  "nets": [{"id": "net:0", "type": "binary", "pins": [], "labels": [], "wires": []}],
  "sections": [],
  "executionOrder": ["mb:..."],
  "warnings": [],
  "unresolved": []
}
```

- The root response also includes `file` and `metric`; nested responses set
  both to `null`.
- Pins carry `net` when resolved. A pin with no `net` is unconnected.
- Wire endpoints merge at shared points (T-junctions). Labels merge by name and
  attach both to wire endpoints and directly to co-located pins; this covers
  labels placed directly on receptacles without a wire.
- `unresolved` reports wire endpoints that attach to no pin, label, or junction.
- Custom microblocks include an `inner` netlist. Its IDs are prefixed with the
  custom node path so they do not collide with the parent graph.
- `executionOrder` is the API's derived topological order of net drivers within
  one scan; dependency cycles produce a warning and a partial order. EIKON
  compiles microblocks into a sequential, once-per-scan execution order, and
  `ssa` renders a one-scan view rather than conventional control-flow code.
  OCL blocks may contain loops.
- `format=markdown` returns a compact human/LLM-readable view; `format=ssa`
  returns the one-scan pseudo-code. `format=json` is the default. JSON includes
  `format: "json"`.
- `includeProperties=true` adds each node's `properties` map.
- `summary=true` (JSON only) omits nodes/nets and returns `format`, `scope`,
  `file`, `metric`, counts, warnings, `unresolvedCount`, and `executionOrder`.
- The `scope` query accepts `root`, `active`, or a nested custom scope; nested
  netlists omit top-level `file` and `metric` and set `scope` to the nested
  path.

### Microblock types

`GET /v1/types` (with optional `scope=root`, `active`, or nested custom scope)
returns the types allowed in the selected logic:

```json
{"types": [{"id": "bbi"}, {"id": "bbo"}], "count": 2}
```

### Edit order / Improved Edit Order

`GET /v1/program/edit-order` returns the control program's edit order; pass
`scope=root/<custom-ref>[/...]` to read a nested custom logic block's order.
Use `includeItems=false` for a compact `count`/`ids`/`referenceNames` response.

```json
{
  "count": 1,
  "order": [
    {
      "position": 0,
      "id": 1794865815652,
      "referenceName": "oat",
      "type": {"id": "bbi", "displayName": "BACnet Binary Input"},
      "coordinates": {"x": 40, "y": 40},
      "editOrderFields": {"Name": "OAT", "Description": "", "Active Text": "On", "Inactive Text": "Off"}
    }
  ],
  "ids": [1794865815652],
  "referenceNames": ["oat"]
}
```

`editOrderFields` is populated from EIKON's edit-order property metadata and
mirrors the values shown in EIKON's Improved Edit Order window;
`includeFields=false` omits it. The scope's
order is returned; nested custom logic uses the same route with
`scope=root/<custom-ref>[/...]`. Edit-order set/move operations update the
modified flag without an EIKON undo memento, so `/v1/undo` does not revert them.

Improved Edit Order groups are persisted in the control program's `EditOrder`
data blob as a JSON map of group name to microblock unique IDs.
`GET /v1/program/edit-order/groups` returns the groups, assigned microblocks,
unassigned microblocks, and unresolved IDs. `PUT /v1/program/edit-order/groups`
replaces the map with `{"groups":{"Group A":["oat", ...], ...}}`; a microblock
may appear in at most one group.

EIKON's public edit-order and data APIs set the program's modified flag
directly without adding an undo memento. Edit-order and group changes are
therefore **not** reverted by `/v1/undo` or `/v1/redo` (unlike
microblock/wire/figure/label/symbol edits). They still validate their full
request before mutating.

`PUT /v1/program/edit-order` (or `POST`) replaces the complete order:

```json
{"order": ["oat", "bo"]}
```

The array must contain every current edit-order microblock exactly once; IDs,
reference names, or objects returned by the getter are accepted. Missing or
extra items return
`400 invalid_edit_order`; duplicate items return
`400 duplicate_edit_order_item`.

`POST /v1/program/edit-order/move` moves one item:

```json
{"microblock": "oat", "position": 2}
{"microblock": "oat", "direction": "up"}
```

Directions are `up`, `down`, `top`, and `bottom`. Provide only one of `to`,
`position`, or `direction`; conflicting selectors return
`400 invalid_edit_order`. The response is the updated edit order.

### Batch layout moves

`POST /v1/layout/move` applies several item moves in one action:

```json
{
  "moves": [
    {"kind": "microblock", "id": "oat", "x": 120, "y": 80},
    {"kind": "label", "id": "label071", "x": 40, "y": 80},
    {"kind": "figure", "id": "text053", "x": 200, "y": 90}
  ],
  "stageLabels": true,
  "rerouteWires": true
}
```

When microblocks are also moving and `stageLabels=true`, labels are moved to
temporary positions first, then figures, then microblocks, then labels are
placed at their final positions. This avoids label/block placement collisions
during layout changes and reduces the operation to one HTTP request. Label-only
layout moves skip staging. All target items must exist; duplicate moves are
rejected. The response's `moved` entries report the resulting coordinates;
EIKON may adjust them slightly for grid or label alignment. If an operation
fails, the endpoint attempts to restore the original positions.
`stageLabels=false` and `rerouteWires=false` are available for special cases.

### Selection and editor context

`GET /v1/selection` returns the visible editor's current selection. Default
`scope` is `active`; use `scope=root` or a nested custom scope to inspect other
logic pages. `POST /v1/selection` sets or clears the selection:

```json
{"items": [{"kind": "microblock", "id": "oat"}, {"kind": "wire", "id": "wire001"}]}
```

Items use `kind` (`microblock`, `wire`, `label`, `figure`) with `id` or
`referenceName`. Pass `{"clear": true}` to clear (or an empty `items` array);
`clear=true` cannot be combined with a non-empty `items` array. The response
has the same shape as `GET /v1/selection`; microblock entries include their
properties when `includeProperties=true` is requested.

```json
{
  "scope": "active",
  "selectionTime": "2026-11-17T15:55:25Z",
  "selection": {
    "empty": false,
    "counts": {"microblocks": 2, "wires": 1, "figures": 0, "labels": 0, "total": 3},
    "bounds": {"x": 40, "y": 40, "width": 300, "height": 120},
    "microblocks": [],
    "wires": [],
    "figures": [],
    "labels": []
  },
  "propertyEditor": {
    "target": null,
    "basis": "multiple-selection",
    "inferred": true,
    "visible": null,
    "surface": null,
    "note": "EIKON shows properties for the focused item only when one item is selected; the visible property panel was not found."
  }
}
```

`bounds` is the union of the selected items. Per-type arrays use the normal
microblock, wire, figure, and label DTOs. `propertyEditor.target` is read from
the visible EIKON property panel/dialog when that Swing surface can be found. If
it cannot be found (for example in CLI mode), the target is inferred from a
single-item selection and marked `inferred: true`. `visible` is `true`/`false`
when EIKON's property editor state was found, otherwise `null`. `surface` is
`docked` or `dialog` for a detected visible editor. `basis` is `property-editor`,
`open-no-target`, `no-visible-property-editor`, `single-selection`,
`multiple-selection`, or `no-selection`. `visible=true` with
`basis=open-no-target` means EIKON's property editor is present but has no
single target.

### Microblock

```json
{
  "id": 1794865815652,
  "referenceName": "oat",
  "type": {"id": "bbi", "displayName": "BACnet Binary Input"},
  "custom": false,
  "coordinates": {"x": 40, "y": 40},
  "bounds": {"x": 32, "y": 32, "width": 120, "height": 24},
  "inputs": [],
  "outputs": [
    {
      "name": "8",
      "description": "",
      "input": false,
      "type": "binary",
      "coordinates": {"x": 152, "y": 48},
      "index": 0
    }
  ],
  "properties": {"reference name": "oat", "display name": "..."}
}
```

`properties` is present only when `includeProperties=true` (and by default in
`GET /v1/microblocks/{id}` and microblock create/update responses). Property
values are strings, even for numeric and boolean properties.

### Wire

```json
{
  "referenceName": "wire001",
  "type": "binary",
  "points": [{"x": 152, "y": 48}, {"x": 288, "y": 48}],
  "bounds": {"x": 152, "y": 48, "width": 137, "height": 1}
}
```

`type` is `binary` or `analog`. `points` is the routed orthogonal polyline.

### Figure

```json
{
  "referenceName": "text001",
  "type": "text-figure",
  "coordinates": {"x": 40, "y": 120},
  "bounds": {"x": 40, "y": 120, "width": 64, "height": 10},
  "text": "API TEST",
  "bold": false,
  "italic": false,
  "vertical": false,
  "size": 8,
  "foreground": "#ff8800",
  "background": "#000000"
}
```

`text`, style, and color fields only appear for applicable figure types.
Geometric types use `rectangle`, `ellipse`, `arc`, `line`, `polygon`, and
`point`; image figures use `image`. Colors accept `#RRGGBB`, opaque
`#FFRRGGBB`, or `[r,g,b]`; EIKON figure colors are opaque, and non-`FF` alpha
returns `400 invalid_color`. DTOs emit `#rrggbb` for opaque colors
(`#aarrggbb` if an existing figure has alpha). Text figures include
`direction` (`normal`/`vertical`), `transparentBackground`, and `glyphSet`
in addition to text/style/color fields. Shape figures include `fillPattern`
and `linePattern`; rectangle/ellipse geometry is reported through `bounds`,
line and polygon figures include `points`, arcs include `center`,
`startPoint`, `endPoint`, `radius`, `startAngle`, and `extentAngle`, and image
figures include `name`, `imageKey`, `width`, and `height` in addition to
`bounds`. `GET /v1/figures/order` returns `scope`, `count`, `order` (reference
names from back to front), and `figures` entries with reference name, type, and
bounds.

### Label

```json
{
  "referenceName": "label001",
  "name": "api_label",
  "input": true,
  "junction": {"x": 39, "y": 163},
  "coordinates": {"x": 39, "y": 163},
  "bounds": {"x": 39, "y": 163, "width": 56, "height": 10}
}
```

Coordinate/bounds values are in EIKON logic-page pixels; the grid is 8 px.
Labels also carry `input`; creation and PATCH accept `input` to set the
label's direction.

### Program settings

`GET /v1/program/settings` returns `file`, `title`, `description`, `metric`,
`equipmentClassification`, `executionRate`, `useUnitaryNaming`,
`suppressLogicPage`, `generic`, lock/security flags, `modified`, `createdBy`,
`lastEditedBy`, `sourceType`, `formatVersion`, `versionInfo`,
`revisionHistory`, `alternateIcon`, `availableIcons`,
`availableEquipmentClassifications`, and `permissions`. `title` is read-only
through settings PATCH. PATCH accepts `description`, `alternateIcon` (an image
name from `availableIcons`, or null/empty/`none`/`none-specified` to clear),
`equipmentClassification`, `executionRate` (non-negative integer), `metric`,
`useUnitaryNaming`, and `suppressLogicPage`. Setting `suppressLogicPage`
requires a permissions marker (`409 permissions_unavailable` otherwise);
changes are rolled back if a later setting fails.

`POST /v1/program/new` creates a new control program. It accepts the same
settings (except `title`), plus `saveCurrent`, `discardCurrent`, and
`makeActive` (must be true; only one active document is supported). Omitting
both save flags saves a modified previous document by default (`saveCurrent`
defaults to `!discardCurrent`); explicitly passing `saveCurrent=false` and
`discardCurrent=false` returns `409 unsaved_document`. If applying settings to
the newly created document fails, it closes the new document and attempts to
reopen the previous file. If EIKON returns no new document, creation throws, or
cleanup/reopening of the previous file fails, the API reports
`500 create_failed` with cleanup and previous-reopen status in the message.

### Property metadata and bulk updates

`GET /v1/microblock-types/{typeId}/properties?scope=...` and
`GET /v1/microblocks/{id}/properties?scope=...` return live `properties`
metadata entries. Entry fields include `name`, `displayName`, `path`
(`{path,attribute}` or null), `editorType`, `hint`, `hintDescription`,
`choices`, `userEditableChoices`, `defaultValue`, `value`, `readOnly`,
`readOnlyMarkable`, `designTimeEditableOnly`, `valueSetOverridable`,
`searchable`, `requiresUpdateUponChange`, `requiresValidationAfterChange`,
`rule`, `helpId`, `gql`, `comparable`, `metadataAvailable`, `radioButton`, and
`triggerValue`; the synthetic `reference name` entry carries a smaller subset.
Responses include `typeId`, `definitionName`, `custom`, `properties`, and
`count`, plus `microblock` for the per-microblock form and `scope` from the
route. `custom` is true when the resolved definition is a custom/multiblock
definition; `typeId=custom` resolves the first existing custom definition in
the program (or a default custom definition when none exists). Type metadata
is checked against the scope's allowed definitions (including
custom-microblock restrictions).

`POST /v1/properties/bulk` accepts either:

```json
{"updates": [{"microblock": "oat", "property": "display name", "value": "OAT", "expectedValue": "Old"}]}
```

or fan-out form `{"microblocks": ["a", "b"], "properties": {"active text": "ON"}}`.
`atomic` defaults true. Validation failures (unknown microblock/property,
duplicate pair, expected-value mismatch, invalid reference name, or duplicate
final reference name) apply nothing and return `400`/`404`/`409
bulk_properties_failed` with per-entry `details.results`; individual entries
carry codes such as `microblock_not_found`, `property_not_found`,
`duplicate_property_update`, `expected_value_mismatch`, and
`invalid_reference_name`. If applying a value fails after validation, earlier
updates are rolled back and the underlying `400 invalid_value` or `404
property_not_found` is returned (also with `details.results`); incomplete
rollback returns `500 bulk_properties_rollback_failed`. With `atomic=false`,
valid entries are applied and failed entries are reported in `results`.

### Find and replace

`POST /v1/find` accepts `query`, `regex` (default false), `caseSensitive`
(default false), `wholeText` (default false), `includeNested` (default true;
alias `includeMultiblocks`), `includeMicroblocks`, `includeLabels`, and
`includeTextFigures` (all default true), plus optional `limit` (default 1000)
and scope. Results include `query`, `regex`, `caseSensitive`, `wholeText`,
`includeNested`, `scope`, `count`, `truncated`, and `matches` with `kind`
(`microblock-property`, `label`, `text-figure`), `scope`, target identity
(`microblock`, `label`, or `figure`), `property`, `value`, and matched text in
`match`. Microblock reference names are searched as the synthetic property
`reference name`.

`POST /v1/replace` uses the same search options except `limit` (all matches are
processed), plus required `replacement` and `apply` (default false). Preview
returns `applied: false`, `preview: true`, `count`, `wouldChange`, `changes`
with `oldValue`/`newValue`, and validation `errors` (including duplicate
reference-name conflicts and grouped-label restrictions). Applying validates
label names, reference-name uniqueness per scope, and grouped-label restrictions
before mutating; failures return `400 replace_validation_failed` with details
and leave the program unchanged. Runtime failures roll back applied changes;
incomplete rollback returns `500 replace_rollback_failed`. Regex replacement
supports Java regular-expression group references (for example `$1`); invalid
patterns return `400 invalid_regex`, and invalid replacement strings return
`400 invalid_replacement` when a replacement is evaluated.

### RNET menu order

`GET/PUT/POST /v1/program/rnet-menu-order` reads/updates EIKON's RNET sensor
display menu configuration (not execution order). GET returns
`showFirstValueFor10Seconds`, `count`, `order` (reference names), and `entries`
with id, referenceName, typeId, definitionName, displayName, rnetTag, boolean
`screens` (`home`, `info`, `diagnostics`, `maintenance`, `alarm`), and
`screenOptions` (`screen`, `displayNameKey`, `selected`). PUT accepts any of:

- `order`: complete array of RNET microblock ids/reference names.
- `showFirstValueFor10Seconds`: boolean.
- `screenOptions`: array of `{microblock, screen, selected, displayNameKey?}`.

Unknown fields return `400 invalid_rnet_menu_order`; incomplete/duplicate
orders return `400 invalid_rnet_menu_order`/`duplicate_rnet_menu_entry`.
Missing screen options return `400 invalid_rnet_screen_options`; ambiguous
options without `displayNameKey` return `400 ambiguous_rnet_screen_option`.

### Program data, general properties, translations, protocol mapping

- `GET /v1/program/data` returns sorted `names` and `count`.
  `GET/PUT/POST/DELETE /v1/program/data/{name}` reads/writes (base64 in
  `data`)/deletes a blob; names are 1-200 chars, must not have leading or
  trailing whitespace, must not be `.`/`..` or contain `..` or path separators
  (`/` or `\`), and base64 data must decode to non-empty bytes. GET returns
  `{name,encoding:"base64",data,size}`; PUT returns
  `{name,size,updated}` where `updated` is true when replacing an existing
  blob; POST is a `201` alias for PUT; DELETE returns `{deleted:true,name}`;
  missing GET/DELETE returns `404 data_not_found`. The internal `EditOrder`
  resource is managed by the edit-order group endpoints: GET/list can read it,
  but PUT/POST/DELETE through the generic data endpoint return
  `400 reserved_data_name`.
- `GET/PUT/PATCH /v1/program/general-properties` reads/sets a map of scalar
  properties (values are converted to strings); setting a key to `null`
  removes it. Single-key GET/PUT/POST/DELETE is available at
  `/v1/program/general-properties/{key}` (POST is a PUT alias). Keys must be
  non-empty/not whitespace-only, single-line, and at most 200 characters;
  collection updates return `{properties,count}`.
- `GET /v1/program/translations` returns `locales` (objects with `locale`) and
  `count`; `GET/PUT/POST/DELETE /v1/program/translations/{locale}`
  reads/replaces/deletes a locale's translation map (POST is a PUT alias).
  Locale tags use a 2-8 letter language and optional 1-8 character alphanumeric
  subtags separated by `_` or `-` (for example `fr`, `en-US`, `zh_Hans`);
  malformed tags such as `en--US` return `400 invalid_locale`. Translation keys
  must not be empty or contain `=`, CR, or LF; values must be scalars (not
  objects/arrays), are converted to strings, and CR/LF characters are replaced
  with spaces. PUT returns `{locale,translations,count,created}`.
- `GET/PATCH/PUT /v1/program/protocol-mapping` with `protocol=lon` and
  `option=program id` or `option=self doc string` reads/updates program-level
  LON mapping properties.
  `GET/PATCH/PUT /v1/microblocks/{id}/protocol-mapping?protocol=n2|modbus|lon`
  reads/updates microblock protocol mapping; `index` selects a LON SNVT mapping,
  and `properties` (comma-separated) limits GET results. Missing mappings or
  unsupported protocol metadata return `404 protocol_mapping_not_available`;
  unknown property names return `404 protocol_property_not_found`. Updates
  validate scalar values and attempt rollback on failure; incomplete rollback
  returns `500 protocol_mapping_rollback_failed`.

### Groups and certification

`GET /v1/groups?scope=...` returns `scope`, `fullyGrouped`, `highestType`,
`count`, and `groups`. Each group has `type` (`regular`/`certified`), `bounds`,
`visualBounds`, member arrays (`microblocks`, `wires`, `labels`, `figures`), and
`regulations` (`certificationName`, `date`, `version`, `url`, `name`,
`description`, `type`). `POST /v1/groups` accepts `{items, type?, regulations?}`
(`type` defaults to `regular`) and returns the updated group list. Overlapping
groups return `409 overlapping_groups`. `POST /v1/groups/ungroup` accepts
`{items, type?}` where `type` is `regular`, `certified`, or `all` (default
`regular`). `PATCH/PUT /v1/groups/certified`
accepts `{items, regulations}` and replaces regulations on the single certified
group intersecting `items`; missing/multiple matches return
`404 certified_group_not_found` / `409 multiple_certified_groups`. Regular
grouping is supported whenever the grouping service is available. Certified
grouping, certified regulation updates, and `type: "certified"` ungroup require
runtime support; check `/v1/status` `capabilities.certifiedGroups`. When
unsupported, certified creation/update and explicit `type: "certified"` ungroup
return `501 certified_groups_unsupported`.

### Graphic properties

`GET /v1/program/graphic-properties` returns `comments`, `count`, and
`properties`. `PATCH/PUT /v1/program/graphic-properties` requires `comments`
(string or null to clear). `GET /v1/microblocks/{id}/graphic-properties`
returns the microblock, `count`, and editable `properties` with `path`,
`editorType`, `displayNameKey`, `gql`,
 `viewBuilderControl`, `common`, `selected`, `comment`, and `multiblockPath`.
 PATCH accepts `{properties: [...]}` where each update is selected by `path`
 (object or `path.attribute` string), `gql`, or `viewBuilderControl`, and can
 set `selected` and/or `comment`; missing selector returns
 `400 graphic_property_selector_required`, unknown target returns
 `404 graphic_property_not_found`. Microblocks inside a custom multiblock have
 no editable graphic-property editor and return
 `409 graphic_properties_unavailable`; all updates are validated before editor state
 is mutated and saved once.

### Symbol export, duplication, and bulk delete

- `POST /v1/symbols/export` writes a signed `.logicsymbol` to `path`
  (`overwrite` default false, `includePreviewImage` default true, `selectedOnly`
  default false). If `path` lacks the `.logicsymbol` suffix, it is appended;
  existing files return `409` unless `overwrite=true`; parent directories must
  exist; `allowedRoots` applies when configured. `selectedOnly=true` with an
  empty selection returns `409 no_selection`. The response reports `exported`,
  target `path`, `size`, `scope`, `selectedOnly`, and counts. Export does not
  modify the control program.
- `POST /v1/logic/duplicate` accepts exactly one of `items`, `selectedOnly`, or
  `all`, plus optional `x`/`y`. It exports the selected logic to a temporary
  symbol and imports it into the scope; duplicate reference names on new
  microblocks are renamed with suffixes such as `_2`, and the response reports
  `renamed` plus new `microblocks`, `figures`, `labels`, and `wires`. An empty
  selection/scope returns `409 no_selection`; failures clean up new items, and
  incomplete cleanup returns `500 duplicate_rollback_failed`.
- `POST /v1/logic/delete` accepts a non-empty `items` array and deletes all
  resolved items in one action. Items still present afterward (for example
  fully grouped/protected items) return `409 delete_failed`; its message reports
  the remaining and selected counts. Success returns
  `{deleted:true,count,scope}`.

### Error

```json
{
  "message": "Missing input",
  "severity": "Fatal",
  "microblocks": ["maxst_adj"],
  "wires": [],
  "labels": []
}
```

`GET /v1/errors` returns
`{"errors": [<Error>, ...], "count": N, "fatalOnly": false, "synchronous": true}`
(`fatalOnly` reflects the query flag); the same error objects appear in the
`errors` array of `GET /v1/program` unless its `summary=true` mode omits them.
`GET/POST /v1/validate` returns the same shape using the same validation rules
(POST accepts `{"fatalOnly": ...}`). Source arrays are empty (`microblocks:
[]`, `wires: []`, `labels: []`) for program-level validation errors with no
attached logic item.

## 5. Mutation semantics

### Action scope and undo

Model edits and most model reads run through EIKON's internal LogicBuilder
action API. Each action gets its own scope for EIKON operations that record an
undo memento. Some routes use other EIKON services directly (status, document
lifecycle, simulation, health/shutdown). Requests are serialized by a single
action executor. Do not expect two concurrent edits to merge into one undo
step. Edit-order, edit-order-group, figure-order, and direct figure-geometry
updates apply without adding an undo memento, so `/v1/undo` does not revert
them; program settings/data, general properties, translations, protocol
mappings, RNET menu order, and graphic-property updates also have uneven undo
coverage. Take a snapshot before relying on undo for those changes.

`/v1/undo` and `/v1/redo` return `changed: true` only when EIKON's undo/redo
stacks changed; calling them with an empty corresponding stack returns
`ok: true, changed: false`.

Model wrapper objects (microblocks, wires, figures, labels) are valid **only
inside the action that created them**. The API serializes DTOs inside that
action and re-resolves objects on the next request. Never cache a wrapper across
requests.

Some errors can only be detected after EIKON creates or begins moving an item
(for example an unknown microblock property name or a placement collision).
The API deletes or reverts the item on failure, but EIKON may still retain the
resulting undo entries and leave `modified=true` even though the request
returned `4xx`.

### Mutation request bodies

| Endpoint | Body |
|---|---|
| `POST /v1/microblocks` | `{"type":"bbi","x":40,"y":40,"properties":{"reference name":"oat"}}` |
| `PATCH /v1/microblocks/{id}` | `{"referenceName":"oat2","x":80,"y":40,"rerouteWires":true,"properties":{"description":"..."}}` |
| `POST /v1/wires` | `{"from":{"microblock":"oat","receptacle":"8"},"to":{"microblock":"bo","receptacle":"8"},"wireType":"binary"}` |
| `POST /v1/figures` | `{"type":"text","x":40,"y":120,"text":"Title","foreground":"#ff8800"}` |
| `PATCH /v1/figures/{id}` | `{"x":80,"y":120,"text":"New title","foreground":"#00ff00"}` |
| `POST /v1/labels` | `{"name":"api_label","x":40,"y":160}` |
| `PATCH /v1/labels/{id}` | `{"name":"new_label","x":48,"y":168}` |
| `POST /v1/symbols` | `{"path":"C:/symbols/oat.logicsymbol","x":40,"y":200}` |
| `POST /v1/symbols/export` | `{"path":"C:/symbols/out.logicsymbol","overwrite":false,"includePreviewImage":true,"selectedOnly":false}` |
| `PATCH/PUT /v1/wires/{id}` | `{"points":[{"x":80,"y":48},{"x":80,"y":56},{"x":288,"y":56},{"x":288,"y":48}]}` |
| `POST /v1/logic/duplicate` | `{"items":[{"kind":"microblock","id":"oat"}],"x":40,"y":200}` or `{"selectedOnly":true}` or `{"all":true}` |
| `POST /v1/logic/delete` | `{"items":[{"kind":"wire","id":"wire001"}]}` |
| `POST /v1/properties/bulk` | `{"updates":[{"microblock":"oat","property":"display name","value":"OAT"}]}` or `{"microblocks":["a","b"],"properties":{"active text":"ON"}}` |
| `POST /v1/find` | `{"query":"needle","regex":true,"caseSensitive":false,"wholeText":false,"includeNested":true}` |
| `POST /v1/replace` | `{"query":"old","replacement":"new","apply":false,"regex":false}` |
| `PUT/POST /v1/program/settings` | `{"description":"...","metric":true,"executionRate":500}` |
| `POST /v1/program/new` | `{"discardCurrent":true,"description":"...","metric":true}` |
| `PUT/POST /v1/program/rnet-menu-order` | `{"order":["a1","a2"],"showFirstValueFor10Seconds":true,"screenOptions":[{"microblock":"a1","screen":"home","selected":true}]}` |
| `PUT/POST /v1/figures/order` | `{"order":["text001","text002"]}` or `{"figure":"text001","action":"front"}` |
| `POST /v1/selection` | `{"items":[{"kind":"microblock","id":"oat"}]}` or `{"clear":true}` |
| `POST /v1/groups` | `{"type":"certified","items":[{"kind":"microblock","id":"a1"}],"regulations":{"name":"...","type":"Title24"}}` |
| `POST /v1/groups/ungroup` | `{"type":"all","items":[{"kind":"microblock","id":"a1"}]}` |
| `PATCH/PUT /v1/groups/certified` | `{"items":[{"kind":"microblock","id":"a1"}],"regulations":{...}}` |
| `PATCH/PUT /v1/program/graphic-properties` | `{"comments":"..."}` |
| `PATCH/PUT /v1/microblocks/{id}/graphic-properties` | `{"properties":[{"gql":".display-name","selected":true,"comment":"..."}]}` |
| `PUT/POST /v1/program/data/{name}` | `{"data":"aGVsbG8="}` |
| `PUT/POST /v1/program/general-properties` | `{"properties":{"key":"value","removeMe":null}}` |
| `PUT/POST /v1/program/translations/{locale}` | `{"translations":{"hello":"bonjour"}}` |
| `PUT/POST /v1/microblocks/{id}/protocol-mapping?protocol=n2` | `{"properties":{"address":"1"}}` |
| `PUT/POST /v1/program/protocol-mapping?protocol=lon&option=program id` | `{"properties":{"program id":"..."}}` |
| `PUT /v1/program/edit-order` | `{"order":["oat","bo"]}` |
| `POST /v1/program/edit-order/move` | `{"microblock":"oat","position":2}` or `{"microblock":"oat","direction":"up"}` |
| `POST /v1/save` | `{}` or `{"path":"C:/path/out.equipment"}` |
| `POST /v1/simulation/start` | `{"stepEveryMs":1000,"oneStepMs":60000,"communicationsOk":true,"startTime":"2026-01-01T08:00:00Z","autoStart":false}` (supply only one of `startTime` or `startTimeMillis`) |
| `POST /v1/simulation/values` | `{"microblock":"oat","property":"default value","value":true}` or `{"values":[...]}` |
| `POST /v1/simulation/settings` | `{"stepEveryMs":500,"oneStepMs":30000,"communicationsOk":true,"startTime":"2026-01-01T08:00:00Z"}`; fields are optional and omitted fields keep their current values (`startTimeMillis` is also accepted instead of `startTime`) |

`x`/`y` are optional for microblocks, figures, labels, and symbols. `wireType`
is optional and must match both receptacles if supplied. A `scope` query
parameter can be added to mutation/read endpoints that accept it.

`POST /v1/simulation/start` defaults to `stepEveryMs=1000`, `oneStepMs=60000`,
`communicationsOk=true`, the current time, and `autoStart=false`.

### Adding microblocks

`POST /v1/microblocks`:

1. Appends the microblock at EIKON's computed append point.
2. Optionally moves it to `x`/`y`.
3. Applies the reference name (`referenceName` or `properties["reference name"]`), if supplied.
4. Applies remaining `properties` in the given order.
5. Returns the DTO and a fresh undo entry.

- The request is rolled back if placement, reference name, or a property fails;
  the just-added microblock is deleted. `properties` must be an object
  (`400 invalid_properties`). The reference name may be supplied as top-level
  `referenceName` or `properties["reference name"]` (not both with different
  values). Unknown types fail with `400`/`404` semantics from EIKON; unknown
  property names return `404 property_not_found`; invalid property values (for
  example invalid OCL text) return `400 invalid_value` with EIKON's validation
  message. Microblock reference names are case-insensitive and unique; a
  duplicate name returns `409 duplicate_reference_name`, and a malformed or
  reserved name returns `400 invalid_reference_name`. Conflicting
  `referenceName` and `properties["reference name"]` values return
  `400 conflicting_reference_name`. Coordinate syntax and the reference name
  are validated before appending; a placement collision is detected after
  appending and the new block is deleted, so those errors do not leave a block
  behind.
- `POST /v1/symbols` snapshots the destination logic before importing and
  removes newly added wires, labels, figures, and microblocks if import or
  placement fails (`409 placement_collision`); incomplete cleanup returns
  `500 symbol_rollback_failed`. A missing/non-file path returns
  `400 invalid_symbol_path`; an unreadable or non-symbol file returns
  `400 invalid_symbol_file`. If EIKON merges no items (empty symbol or merge
  disallowed), it returns `409 symbol_import_failed`. The response lists the new
  microblocks, figures, labels, and wires.

### Updating microblocks

`PATCH /v1/microblocks/{id}` can rename, move, or set properties. `properties`
must be an object (`400 invalid_properties`). Duplicate reference names return
`409 duplicate_reference_name`; malformed or reserved reference names return
`400 invalid_reference_name`; invalid property values return
`400 invalid_value`; unknown properties return `404 property_not_found`. The
server snapshots the microblock's position, reference name, and affected property
values and attempts to roll them back if a later step fails. Incomplete rollback
returns `500 microblock_rollback_failed`. A failed request may still leave EIKON
undo entries for the rolled-back changes.

`DELETE /v1/microblocks/{id}` deletes only the microblock. EIKON removes the
block's junction connections but leaves attached wires in the logic as dangling
wires; inspect the logic and delete unwanted wires with
`DELETE /v1/wires/{id}`.

Moving a connected microblock defaults to `rerouteWires: true`: the server
captures attached wires, moves the block, and reroutes those wires to the new
receptacle coordinates. If any reroute fails, the block is moved back, wires are
restored, and the request returns `409 wire_reroute_failed`. If rollback itself
cannot be verified, it returns `500 wire_reroute_rollback_failed`. Set
`rerouteWires: false` for a raw coordinate change that leaves wire geometry
untouched. Attached wires are rerouted, including wires whose far endpoint is a
label, T-junction, or dangling point; the far endpoint is preserved. Labels are
not moved automatically even when they sit on a moved receptacle, so update
labels explicitly when needed. If a target receptacle is connected to the
interior of a wire, the move is rejected with `409 wire_reroute_unsupported`
rather than silently disconnecting it.

### Wiring

`POST /v1/wires` creates a temporary wire and routes it between an output and
an input. The wire type must match both receptacles. Unknown microblocks or
receptacles return `404`; invalid direction/type combinations return `400`
(`invalid_connection`, `connection_type_mismatch`, or `invalid_wire_type`). If
EIKON's router rejects the path, the server deletes the temporary wire and
returns `409 wire_connection_failed`; no connection is left behind.

`PATCH/PUT /v1/wires/{id}` accepts `{points:[{x,y},...]}` to replace the routed
path. Points must keep the existing start/end coordinates, have no consecutive
duplicates, and use horizontal or vertical segments (`400 invalid_points`
otherwise). EIKON may snap points to the grid and eliminate collinear points.
If EIKON's wire editor rejects the path, the wire is unchanged and the request
returns `409 wire_update_failed`; if EIKON changes the endpoints, the server
restores the old path and returns `409 wire_update_failed`. Wires inside a group
cannot be edited (`409 wire_update_failed`).

### Figures and labels

Figure/label creation uses EIKON's native append editors and returns the
resulting DTO. Label positions can differ slightly from requested coordinates
because EIKON adjusts label bounds. Use the returned `coordinates`/`bounds`.

`PATCH /v1/figures/{id}` moves any figure (including point figures) and edits
text/color/style fields on text figures. Request fields are validated before the figure is changed; an
invalid color/size/boolean fails without moving the figure. Color fields are
accepted only for color-capable figures. EIKON figure colors are opaque: colors
accept `#RRGGBB`, opaque `#FFRRGGBB`, or `[r,g,b]`; non-`FF` alpha returns
`400 invalid_color`. Font size is applied through EIKON's glyph editor and
verified by reading it back; unsupported sizes return `400 invalid_figure_size`
without moving or changing other fields. If a later operation fails, changed
fields and position are rolled back; incomplete rollback returns
`500 figure_rollback_failed`.

PATCH also supports:

- shape/image geometry: rectangle/ellipse/image `width`/`height`, arc
  `radius`/`startAngle`/`endAngle`, and line/polygon `points`; rectangle/ellipse
  dimensions must be > 1, arc radius > 0, and image dimensions > 0;
- text figure `direction` (`normal`/`vertical`), `transparentBackground`, and
  `glyphSet` (validated against EIKON's glyph sets);
- shape `fillPattern`/`linePattern`, using EIKON pattern keys (for example line
  patterns `solid`, `1`, `2`, `3`, `4`, `6`; fill `none`/`not-filled` clears).

At creation, `POST /v1/figures` supports `text`/`text-figure`, `rectangle`,
`ellipse`, `arc`, `line`, `polygon`, `point` (foreground/position), and `image`
(base64 `data`, optional `name`), plus the new pattern/direction/transparency/
glyph-set fields and optional geometry. Rectangle/ellipse width and height must
be greater than 1, arc radius must be positive
(`400 invalid_figure_dimensions`), and line/polygon points must survive EIKON's
minimum effective point checks (`400 invalid_points`). `POST /v1/figures`
validates position, type-specific geometry, colors, and text font size before
appending the figure, so those validation errors do not leave a figure or undo
entry. It rejects empty or undecodable image data with `400 invalid_image_data`
(whitespace in base64 input is ignored). Line and polygon creation uses EIKON's
native line-creation editor once per figure (avoiding duplicate items from the
add-on builder). Label names are validated with EIKON's label text rule before
any create/move/rename operation, so invalid names return `400
invalid_label_name` without modifying the label or adding undo entries. Creation
rejects invalid names instead of accepting EIKON's fallback.

 `GET /v1/figures/order` lists figure paint order (back to front).
 `PUT/POST /v1/figures/order` accepts either a complete `order` array of figure
 reference names or 0-based list indices, or `{figure, action}` where action is
 `front`, `forward`, `backward`, or `back`. Because paint order is back-to-front,
 `front` moves a figure to the end of the list and `back` moves it to the start.
 Providing both forms returns `400 invalid_figure_order`. Missing/duplicate/
 unknown figures return `400`/`404`; direct figure-order changes are not recorded
 in EIKON's undo history.

Labels support rename, move, and `input` direction changes. If EIKON ignores a
valid rename (for example a grouped label), the API returns `409
label_rename_failed`; failed direction changes return `400 invalid_label_input`
or `409 label_input_failed`. Labels are functional net connectors when placed
on a receptacle.

### Saving

Program data, general properties, translations, protocol mappings, RNET menu
order, program graphic comments, and bulk/atomic property updates validate
their inputs and attempt rollback when a later write fails; incomplete rollback
returns `500 *_rollback_failed` with an endpoint-specific code. Microblock
graphic-property updates resolve all requested properties before saving once;
group and certification endpoints delegate to EIKON's grouping service.
Permission edits and control-program lock/unlock are not exposed yet.

`POST /v1/save` uses EIKON's normal control-program save path:

- `{}` saves the current file.
- `{"path":"..."}` performs save-as when `allowSaveAs` is true and the path is
  allowed by `allowedRoots` when that list is non-empty.
- A new, unsaved program has `file: null`; a plain save fails until a path is
  supplied.
- EIKON may display a save progress dialog. The action runs off the EDT to
  avoid blocking on EIKON's UI-thread wait, but it can still block on UI.
- The API verifies that `isModified` cleared and that save-as produced the
  requested target; silent EIKON save rejection returns `500 save_failed`.

## 6. Simulation state machine

Simulation uses EIKON's internal simulator APIs, which:

1. Compile the current control program to a temporary `.equipment` file.
2. Create a simulated control program from it.
3. Run that copy through EIKON's simulator.

The real control program is not edited. `end` deletes the temporary file.

### States

```text
not initialized
  --start--> initialized, running=false
  --step--> initialized, running=false (one step, time advances)
  --run--> initialized, running=true
  --stop--> initialized, running=false
  --end--> not initialized
```

- `start` fails with `409 simulation_init_failed` when EIKON cannot compile the
  program; `details` contains the compiler errors.
- EIKON's simulator start call catches start failures internally. The API
  compares the simulator error interaction before and after start and returns
  `500 simulation_start_failed` (with error details) instead of reporting
  `running: true` when start failed. `run` and a running `settings` restart use
  the same check.
- `step` captures both EIKON serialization errors and runtime simulator errors;
  if a step reports an error it returns `500 simulation_step_failed` with
  details. Status responses include `errors` (harness errors from setup/value
  updates) and `runtimeErrors` (messages reported by the running simulator).
- `start` is pinned to the control program that was active. API `open`/`close`
  ends the active simulation automatically; if programs are switched or closed
  through the EIKON UI, call `end` and start again.
- `values` is rejected with `409 simulation_running` while continuous
  simulation is running. Stop first.
- `step` is rejected while running.
- `run` uses the intervals already configured. Call `settings` first if you
  need different timing.
- `settings` updates EIKON's simulation settings; if it was running, EIKON
  stops and restarts it. If EIKON reports a restart failure, the API stops the
  editor and reports `500 simulation_start_failed`.

### Sample values

`POST /v1/simulation/values`:

```json
{"microblock":"sim_parb","property":"default value","value":true}
```

or:

```json
{"values":[
  {"microblock":"sim_parb","property":"default value","value":true},
  {"microblock":"sim_ai","property":"present value","value":72.5}
]}
```

Behavior:

- `microblock` is a **reference name** (case-insensitive; simulation does not
  resolve unique ids).
- `property` is an external property name. Use `eikon_get_microblock_reference`
  or `eikon_get_microblock` to discover names.
- Values are converted to strings before EIKON applies them. For binary
  properties use JSON `true`/`false`; `"true"` also works. `On`/`Off` are
  output display strings, not reliable input values.
- An empty `values` list returns `400 invalid_simulation_value`. Property
  names/paths and scalar values are validated before any value is applied.
  EIKON can still reject a value during `updateValue`; the API restores any
  earlier values from that request and returns `400 simulation_value_failed`
  with `errors` and an empty `applied` list plus `restored` entries. Incomplete
  restoration returns `500 simulation_value_rollback_failed` with details.
- The simulated compiler uses compiled-property transformations; some property
  changes may not affect an output until a later step.

### Outputs

`outputs` is a list of **output receptacles in the simulated control program's
root logic block**:

```json
{"microblock":"sim_parb","outputIndex":0,"outputName":"8","value":"On"}
```

Values are strings. Binary outputs are `On`/`Off`; analog values use EIKON's
`#.##` formatting. Outputs are a snapshot; during continuous `run` the timer
thread can advance between status reads, so treat values as transient. For
deterministic agent tests, use `step`.

OCL outputs update at the `EXITPROG` line and may require more than one step.
Delays and `EVERY` structures also require multiple steps to settle.

## 7. Image rendering

`GET /v1/image` renders the complete logic page including microblocks, wires,
labels, figures, and group outlines using EIKON's logic painter with the page
translated to include negative-coordinate items (falling back to EIKON's
default logic image generator if direct painting is unavailable).

- EIKON's page bounds always include `(0,0)` and `(1000,1000)` inclusive, so
  the page image is at least 1001 x 1001 px. The API crops to content bounds by
  default (`crop=true`),
  clipping the requested crop to the actual page image after accounting for
  negative coordinates.
- `padding` adds pixels around the crop (default 8).
- If `background` is supplied it is authoritative. Otherwise
  `transparent=true` gives ARGB and `transparent=false` defaults to white.
- `maxWidth`, `maxHeight`, and `maxPixels` scale down while preserving aspect
  ratio. `maxPixels=0` uses the configured `maxImagePixels` cap. The configured
  `maxImagePixels` is also a hard pre-render page pixel cap computed from the
  same inclusive page bounds EIKON allocates (including negative-coordinate
  items) for both crop modes; oversized pages return `400 image_too_large`
  before allocation.
- The image does **not** include the EIKON viewport, cursor, selection, grid,
  or surrounding UI. It is a rendered program, not a desktop screenshot.
- Image rendering may be affected by the EDT if the UI is busy.

## 8. OCL

- The OCL program text is stored in the microblock's **`ocl text`** property.
- OCL is not case-sensitive.
- The variable declaration section uses `TITLE`, `AINPUT`, `AOUTPUT`,
  `DINPUT`, `DOUTPUT`, `PAR`, `TIMER`, and `VAR`.
- Input/output declarations are comma-separated names. In EIKON 11.0.002,
  quoted descriptions after `AINPUT`/`AOUTPUT` are tokenized as additional
  declaration names; use comma-separated names and put descriptions elsewhere.
- Outputs update only when execution reaches `EXITPROG`.
- `IF`, `WHILE`, `EVERY`, `DELAY`, `GOSUB`, `GOTO`, and functions are documented
  in the packaged OCL reference.
- The sample program from the EIKON OCL help example is transcribed in
  `docs/ocl-reference.md`, including the 11.0.002-compatible declaration form.

## 9. Errors, timeout, and concurrency

| Status | Typical meaning |
|---|---|
| 200/201 | Success |
| 400 | Invalid JSON/encoding, number, boolean, scope, color, reference name/conflict, points, figure dimensions/fields/size, label name, edit-order/group input (including duplicates), properties or property values, simulation settings/values/start time, background/image data/image options, wiring, path, or invalid symbol file |
| 401 | Missing/invalid Authorization header or bearer token |
| 403 | Non-loopback, browser Origin, invalid Host, save-as disabled, path outside `allowedRoots` |
| 404 | Unknown endpoint, microblock, wire, figure, label, receptacle, property, or label group |
| 405 | Method not allowed (including wrong method on a known route) |
| 409 | No active control program/logic, unsaved document, multiple documents open, duplicate reference name, empty edit order, placement collision, wire collision/failure or unsupported mid-span reroute, close failure/veto, symbol import failure, file exists, locked control program, failed label rename, ambiguous label display name, overlapping/conflicting groups, missing selection, or simulation state conflict (not started/already started/running) |
| 413 | Request body too large |
| 500 | Unexpected EIKON/Groovy failure, open/save verification failure, simulation start/step failure, or incomplete rollback/cleanup (endpoint-specific `*_rollback_failed` codes) |
| 501 | Requested feature is unavailable in the installed WebCTRL runtime (for example `certified_groups_unsupported` when certified group classes are absent) |
| 503 | Binding fallback, or control-program/simulation operations unavailable |
| 504 | Action exceeded `actionTimeoutSeconds` (default 120) |

- Requests are serialized through one action executor even though the HTTP
  listener has a small worker pool.
- EIKON compiles microblocks into a sequential, once-per-scan execution order
  derived from their dependencies. The netlist `executionOrder` and `ssa` views
  approximate that single scan, not concurrent block execution.
- On `504`, the timed-out action is cancelled if it has not started; a `504`
  does **not** guarantee an action already running was cancelled—it may still
  complete.
- Long image renders and UI dialogs can delay later requests.
- `useEdt=true` marshals mutations to the Swing EDT. `save`, `undo`, and `redo`
  run off the EDT because EIKON's progress/undo dialogs wait on the UI thread
  and must not be invoked from it.

## 10. MCP wrapper behavior

- Transport is stdio. The wrapper is launched by the MCP client, not by EIKON.
- Discovery:
  - `EIKON_HANDSHAKE` points at `handshake.json`; otherwise the wrapper checks
    `EIKON_API_HOME`, then the default `%LOCALAPPDATA%\EikonRestApi\` (or
    `~/EikonRestApi` fallback), or
  - `EIKON_API_URL` + `EIKON_API_TOKEN` override discovery together; supplying
    only one returns an error instead of mixing discovery sources.
- The handshake is re-read per request, so an EIKON restart needs no wrapper
  restart.
- Transport timeouts are reported separately from connection failures and note
  that the action may still complete; check state before retrying.
- HTTP errors become MCP `ToolError` results (`isError=true`) with the API's
  error text, `code`, and JSON-serialized `details` (including compiler output).
- `eikon_render_png` returns an MCP image content block, not JSON.
- Mutating/delete tools carry MCP annotations; clients may prompt.
- Scoped MCP tools accept `root`, `active`, or
  `root/<custom-ref>[/<embedded-ref>...]`; nested segments are URL-encoded.
  Types, logic, netlist, edit-order, find/replace, inner logic, figure order,
  groups, protocol mappings, graphic properties, selection, and item mutation
  tools use this scope helper.
- New tool families cover program settings/new, property metadata/bulk updates,
  inner custom logic, regex/literal find/replace, RNET menu order, symbol
  export/duplication/bulk delete, program data/general properties/translations/
  protocol mappings, groups/certification, graphic properties, and selection.
  `eikon_find` and `eikon_replace` reject empty queries; `eikon_replace`
  defaults to preview (`apply=false`). Typed request models use camelCase
  aliases for API fields and reject unknown fields where defined, matching the
  REST contract.
- The wrapper does not expose arbitrary Groovy evaluation. File access is
  limited to the program open/save-as and symbol import/export paths accepted by
  the API; when the API's `allowedRoots` is configured, those paths are
  restricted.
- Task-oriented workflow skills are exposed as MCP prompts and as resources
  under `eikon://skills` (index) and `eikon://skills/<name>`. Canonical skill
  files live in `skills/<name>/SKILL.md` and are bundled in
  `mcp/src/eikon_mcp/data/skills/` with the other server data. Skills are
  workflow guidance; this document remains the behavioral contract.
- `eikon_get_microblock_reference` and `eikon_get_ocl_reference` are static
  references; `/v1/types` is authoritative for the current program/license.

## 11. Known gaps and version coupling

- Covered: current LogicBuilder control program, its root/active/nested custom
  logic, microblocks, wires, figures (including point, patterns, geometry edits,
  and figure order), labels, symbols/export/duplication, images, save,
  undo/redo, selection get/set/clear, edit order/Improved Edit Order fields,
  program settings/new, data/general properties/translations, protocol
  mappings, RNET menu order/screen options, graphic properties, regular/
  certified groups, find/replace, bulk property updates, simulation, and OCL
  text.
- Not covered yet: permission changes and control-program lock/unlock editing
  (intentionally deferred for a follow-up), controller execution/download,
  SiteBuilder, ViewBuilder, EquipmentBuilder, EIKON app/window management,
  viewport screenshots, and arbitrary UI actions.
- Protocol mappings depend on microblocks/meta microblocks actually carrying N2,
  Modbus, or LON metadata; missing metadata returns `404
  protocol_mapping_not_available`. Grouping/certification uses EIKON's internal
  grouping service; UI feature flags can report unsupported in CLI mode even
  though the underlying operations work, so the API does not gate on those UI
  flags beyond runtime capability detection for certified groups. RNET menu
  order requires EIKON's RNET menu editor/choice metadata and only includes
  RNET-capable microblocks.
- Program title is read-only; `suppressLogicPage` requires a permissions marker.
- `allowedRoots` applies to startupFile, open, save-as, symbol import, and
  symbol export.
- The script relies on EIKON's internal LogicBuilder extension, simulator, and
  image-rendering APIs, which are not a formal public contract. Tested with
  EIKON 9.0.002, 10.0.002, and 11.0.002; re-run integration tests after
  upgrades. Use `/v1/status` `eikonVersion`/`capabilities` for runtime feature
  detection.
- The static microblock reference contains 179 entries generated from the
  EIKON 11.0.002 microblock help; older versions may expose different
  microblock sets/properties. `/v1/types` returns the types allowed by the
  current installation, license, and control-program type.
- Netlist connectivity is derived geometrically from wires, labels, and
  receptacle coordinates. Orthogonal wire segments are indexed by coordinate;
  diagonal segments use a linear fallback. Unusual constructs can appear in
  `warnings` or `unresolved`; nested custom-logic traversal is capped at depth 5.
- Property-editor state is read by best-effort reflection into EIKON's UI
  state; the public API exposes selection but not the properties panel state.
  If that state cannot be found, selection reports an inferred single-item
  target.
- `config.json` must be a JSON object; malformed JSON or invalid value types
  fail startup. `bindHost` must resolve to a loopback address. `startupFile`,
  open, save-as, and symbol paths are unrestricted unless `allowedRoots` is set.
- Edit-order and edit-order group updates are not recorded in EIKON's undo
  history because EIKON updates the modified flag without an undo memento; use
  the getter to snapshot them before changing if you need manual rollback.
