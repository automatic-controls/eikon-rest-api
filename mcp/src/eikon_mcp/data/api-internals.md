# EIKON API internals

This document describes the behavior an agent needs to use the API correctly
without inspecting EIKON's internal implementation. It complements the endpoint
catalog and examples in the project README.

Validated against EIKON 11.0.002, `logicbuilder-api-addon-1.12.0`, and the
in-process script plugin.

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
- One `handshake.json` is written per API home. Running a second server
  overwrites discovery for the first; treat one active EIKON instance per
  handshake as the supported case.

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

Many read/mutation endpoints accept `scope=root|active`:

- `root`: the control program's root logic (`ControlProgram.getLogic()`).
- `active`: whichever logic block is currently visible in EIKON
  (`getActiveLogic()`). This can be an inner custom microblock or imported
  symbol logic, not necessarily the root.

Default is `root`.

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
Microblock reference names are 1-40 characters, start with a letter, contain
only letters, digits, `_`, or `-`, and cannot be reserved names (`program` or
`cpmeta`).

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

`mode` is normally `system`. If the script runs without
`LogicBuilderExtensionLord`, it reports `binding-fallback` and
ControlProgram-only endpoints may return `503`; `/v1/status` itself remains
available in both modes. When no control program is active, or in fallback mode
without a bound logic, `activeControlProgram` is `false`, `file`/`metric`/
`modified`/`locked`/`undoSize`/`redoSize` are `null`, `bounds` is `null`, and
counts are zero. `file` is `null` for an unsaved program. `counts` are for the
root logic.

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
`409 control_program_locked`. `errors` is the same data as `GET /v1/errors`.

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

- Pins carry `net` when resolved. A pin with no `net` is unconnected.
- Wire endpoints merge at shared points (T-junctions). Labels merge by name and
  attach both to wire endpoints and directly to co-located pins; this covers
  labels placed directly on receptacles without a wire.
- `unresolved` reports wire endpoints that attach to no pin, label, or junction.
- Custom microblocks include an `inner` netlist. Its IDs are prefixed with the
  custom node path so they do not collide with the parent graph.
- `executionOrder` is a topological order of net drivers within one scan. EIKON
  microblocks execute sequentially, once per scan; `ssa` renders that one-scan
  view and is not conventional control-flow code. OCL blocks may contain loops.
- `format=markdown` returns a compact human/LLM-readable view; `format=ssa`
  returns the one-scan pseudo-code. `format=json` is the default. JSON includes
  `format: "json"`.
- `includeProperties=true` adds each node's `properties` map.
- `summary=true` (JSON only) omits nodes/nets and returns counts, warnings,
  unresolved count, and execution order.

### Microblock types

`GET /v1/types` (with optional `scope=root|active`) returns the types allowed in
the selected logic:

```json
{"types": [{"id": "bbi"}, {"id": "bbo"}], "count": 2}
```

### Edit order / Improved Edit Order

`GET /v1/program/edit-order` returns the root control program's edit order.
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

`editOrderFields` is populated from
`MicroblockDefinition.getEditOrderProperties()` and mirrors the values shown in
EIKON's Improved Edit Order window; `includeFields=false` omits it. The order is
the root program order; multiblock/inner edit order is not exposed by the public
EIKON API.

Improved Edit Order groups are persisted in the control program's
`EditOrder` data object as a JSON map of group name to microblock unique IDs.
`GET /v1/program/edit-order/groups` returns the groups, assigned microblocks,
unassigned microblocks, and unresolved IDs. `PUT /v1/program/edit-order/groups`
replaces the map with `{"groups":{"Group A":["oat", ...], ...}}`; a microblock
may appear in at most one group.

EIKON's public `EditOrderEditor.setEditOrder` and `DataEditor.addData` paths set
the program's modified flag directly without adding an undo memento. Edit-order
and group changes are therefore **not** reverted by `/v1/undo` or `/v1/redo`
(unlike microblock/wire/figure/label/symbol edits). They still validate their
full request before mutating.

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
`scope` is `active`; use `scope=root` to inspect root-page selection.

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
Geometric types use `rectangle`, `ellipse`, `arc`, `line`, `polygon`; image
figures use `image`. Colors accept `#RRGGBB`, opaque `#FFRRGGBB`, or `[r,g,b]`;
EIKON figure colors are opaque, and non-`FF` alpha returns `400 invalid_color`.
DTOs emit `#rrggbb` for opaque colors (`#aarrggbb` if an existing figure has
alpha).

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

`GET /v1/errors` returns `{"errors": [<Error>, ...], "count": N}`; the same
errors appear in the `errors` array of `GET /v1/program`.

## 5. Mutation semantics

### Action scope and undo

Model edits and most model reads run through:

```text
LogicBuilderExtensionLord
  -> ControlProgramManager
  -> ControlProgramReference.runAction / LogicReference.runAction
```

Requests that use `runAction` get their own action scope for EIKON operations
that record an undo memento. Some routes use other EIKON services directly
(status, document lifecycle, simulation, health/shutdown). Requests are
serialized by a single action executor. Do not expect two concurrent edits to
merge into one undo step. Edit-order and edit-order group updates are the
documented exception: EIKON applies them without an undo memento, so `/v1/undo`
does not revert them.

`Microblock`, `Wire`, `Figure`, and `Label` wrappers are valid **only inside the
`runAction` action that created them**. The API serializes DTOs inside that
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
  `400 conflicting_reference_name`. Coordinates and the reference name are
  validated before appending, so those errors do not leave a new block or undo
  entry.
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

### Figures and labels

Figure/label creation uses EIKON's native append editors and returns the
resulting DTO. Label positions can differ slightly from requested coordinates
because EIKON adjusts label bounds. Use the returned `coordinates`/`bounds`.

`PATCH /v1/figures/{id}` moves any figure and edits text/color/style fields on
text figures. Request fields are validated before the figure is changed; an
invalid color/size/boolean fails without moving the figure. Color fields are
accepted only for color-capable figures. EIKON figure colors are opaque: colors
accept `#RRGGBB`, opaque `#FFRRGGBB`, or `[r,g,b]`; non-`FF` alpha returns
`400 invalid_color`. Font size is applied through EIKON's glyph editor and
verified by reading it back; unsupported sizes return `400 invalid_figure_size`
without moving or changing other fields. If a later operation fails, changed
fields and position are rolled back; incomplete rollback returns
`500 figure_rollback_failed`. Shape geometry (`width`, `height`, `radius`,
`startAngle`, `endAngle`, `points`) and image bytes (`data`, `name`) are set at
creation only; the public EIKON API does not expose setters for those fields and
PATCH rejects them with `400 invalid_figure_fields`. At creation,
rectangle/ellipse width and height must be greater than 1, arc radius must be
positive (`400 invalid_figure_dimensions`), and line/polygon points must survive
EIKON's minimum effective point checks (`400 invalid_points`).
`POST /v1/figures` validates position, type-specific geometry, colors, and text
font size before appending the figure, so those validation errors do not leave a
figure or undo entry. It rejects empty or undecodable image data with
`400 invalid_image_data` (whitespace in base64 input is ignored). Label names
are validated with EIKON's label text rule before any create/move/rename
operation, so invalid names return `400 invalid_label_name` without modifying
the label or adding undo entries. Creation rejects invalid names instead of
accepting EIKON's fallback.
Labels support rename and move; if EIKON ignores a valid rename (for example a
grouped label), the API returns `409 label_rename_failed`. Labels are functional
net connectors when placed on a receptacle.

### Saving

`POST /v1/save` uses EIKON's normal `ControlProgram.save()` path:

- `{}` saves the current file.
- `{"path":"..."}` performs save-as when `allowSaveAs` is true and the path is
  allowed by `allowedRoots` when that list is non-empty.
- A new, unsaved program has `file: null`; a plain save fails until a path is
  supplied.
- EIKON may display a save progress dialog. The action runs off the EDT to
  avoid EIKON's `invokeAndWait` error, but it can still block on UI.
- The API verifies that `isModified` cleared and that save-as produced the
  requested target; silent EIKON save rejection returns `500 save_failed`.

## 6. Simulation state machine

Simulation uses EIKON's `SimulationService` / `SimulationEditor`, which:

1. Compiles the current control program to a temporary `.equipment` file.
2. Creates a `SimulatedControlProgram` from it.
3. Runs that copy through EIKON's GCP simulator.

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
- EIKON's `SimulationEditor.start()` catches start failures internally. The API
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
- `settings` calls EIKON's `setSimulationSettings`; if it was running, EIKON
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
- An empty `values` list returns `400 invalid_simulation_value`. All entries in
  a request are validated before any value is applied, so a validation error
  leaves the simulation unchanged. EIKON can still reject a value during
  `updateValue`; the API checks its error interaction after each entry and
  returns `400 simulation_value_failed` with `errors` and the list of values
  already `applied`.
- The simulated compiler uses compiled-property transformations; some property
  changes may not affect an output until a later step.

### Outputs

`outputs` is a list of **output receptacles in the current logic block**:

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
translated to include negative-coordinate items (falling back to
`Logic.generateImage(true)` if direct painting is unavailable).

- EIKON sizes the page with `calculateSmallestRectangle(true)`, which always
  includes `(0,0)` and `(1000,1000)` inclusive, so the page image is at least
  1001 x 1001 px. The API crops to content bounds by default (`crop=true`),
  clipping the requested crop to the actual page image after accounting for
  negative coordinates.
- `padding` adds pixels around the crop (default 8).
- If `background` is supplied it is authoritative. Otherwise
  `transparent=true` gives ARGB and `transparent=false` defaults to white.
- `maxWidth`, `maxHeight`, and `maxPixels` scale down while preserving aspect
  ratio. `maxPixels=0` uses the configured `maxImagePixels` cap. The configured
  `maxImagePixels` is also a hard pre-render source cap computed from the same
  inclusive page bounds EIKON allocates (including negative-coordinate items)
  for both crop modes; oversized pages return `400 image_too_large` before
  allocation.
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
- The sample program from the EIKON help screenshot is transcribed in
  `docs/ocl-reference.md`, including the 11.0.002-compatible declaration form.

## 9. Errors, timeout, and concurrency

| Status | Typical meaning |
|---|---|
| 200/201 | Success |
| 400 | Invalid JSON/encoding, number, boolean, scope, color, reference name/conflict, points, figure dimensions/fields/size, label name, edit-order/group input (including duplicates), properties or property values, simulation settings/values/start time, background/image data/image options, wiring, path, or invalid symbol file |
| 401 | Missing/invalid Authorization header or bearer token |
| 403 | Non-loopback, browser Origin, invalid Host, save-as disabled, path outside `allowedRoots` |
| 404 | Unknown endpoint, microblock, wire, figure, label, receptacle, property, or label group |
| 405 | Method not allowed (including wrong method on a known fixed route) |
| 409 | No active control program/logic, unsaved document, multiple documents open, duplicate reference name, empty edit order, placement collision, wire collision/failure or unsupported mid-span reroute, close failure/veto, symbol import failure, locked control program, failed label rename, ambiguous label display name, or simulation state conflict (not started/already started/running) |
| 413 | Request body too large |
| 500 | Unexpected EIKON/Groovy failure, open/save verification failure, simulation start/step failure, incomplete microblock/figure/label/layout/reroute/symbol rollback |
| 503 | Binding fallback, or ControlProgram/SimulationService operations unavailable |
| 504 | Action exceeded `actionTimeoutSeconds` (default 120) |

- Requests are serialized through one action executor even though the HTTP
  listener has a small worker pool.
- EIKON microblocks execute sequentially, once per scan, in dependency order.
  The netlist `executionOrder` and `ssa` views describe that single scan, not
  concurrent block execution.
- On `504`, the timed-out action is cancelled if it has not started; a `504`
  does **not** guarantee an action already running was cancelled—it may still
  complete.
- Long image renders and UI dialogs can delay later requests.
- `useEdt=true` marshals mutations to the Swing EDT. `save`, `undo`, and `redo`
  run off the EDT because EIKON's own progress/undo callbacks call
  `invokeAndWait`.

## 10. MCP wrapper behavior

- Transport is stdio. The wrapper is launched by the MCP client, not by EIKON.
- Discovery:
  - `EIKON_HANDSHAKE` points at `handshake.json`; otherwise the wrapper checks
    `EIKON_API_HOME`, then the default `%LOCALAPPDATA%\EikonRestApi\` (or
    `~/EikonRestApi` fallback), or
  - `EIKON_API_URL` + `EIKON_API_TOKEN` override discovery.
- The handshake is re-read per request, so an EIKON restart needs no wrapper
  restart.
- HTTP errors become MCP `ToolError` results (`isError=true`) with the API's
  error text, `code`, and JSON-serialized `details` (including compiler output).
- `eikon_render_png` returns an MCP image content block, not JSON.
- Mutating/delete tools carry MCP annotations; clients may prompt.
- The wrapper does not expose arbitrary Groovy evaluation. File access is
  limited to the program open/save-as and symbol-import paths accepted by the
  API; when the API's `allowedRoots` is configured, those paths are restricted.
- `eikon_get_microblock_reference` and `eikon_get_ocl_reference` are static
  references; `/v1/types` is authoritative for the current program/license.

## 11. Known gaps and version coupling

- Covered: current LogicBuilder control program, its root/active logic,
  microblocks, wires, figures, labels, symbols, images, save, undo/redo,
  selection context, root edit order/Improved Edit Order fields, simulation,
  and OCL text.
- Not covered: controller execution/download, SiteBuilder, ViewBuilder,
  EquipmentBuilder, EIKON app/window management, viewport screenshots, and
  arbitrary UI actions.
- The internal classes (`LogicBuilderExtensionLord`, `SimulationEditor`,
  `SimulatorImpl`, `LogicImageGenerator`) are EIKON implementation APIs, not a
  formal public contract. Pin to EIKON 11.0.002 and re-run integration tests
  after upgrades.
- The static microblock reference contains 179 entries from the script-plugin
  help; the live `/v1/types` list for this installation returned 170 allowed
  types. Availability depends on license and control-program type.
- Netlist connectivity is derived geometrically from wires, labels, and
  receptacle coordinates. Orthogonal wire segments are indexed by coordinate;
  diagonal segments use a linear fallback. Unusual constructs can appear in
  `warnings` or `unresolved`; nested custom-logic traversal is capped at depth 5.
- Property-editor state is read by best-effort reflection on EIKON's
  `Application`/`PropertyEditorLord`; the public API exposes selection but not
  the properties panel state. If that state cannot be found, selection reports
  an inferred single-item target.
- `config.json` must be a JSON object; malformed JSON or invalid value types
  fail startup. `bindHost` must resolve to a loopback address. `startupFile`,
  open, save-as, and symbol paths are unrestricted unless `allowedRoots` is set.
- Edit-order and edit-order group updates are not recorded in EIKON's undo
  history because those public API methods set the modified flag without an
  undo memento; use the getter to snapshot them before changing if you need
  manual rollback.
