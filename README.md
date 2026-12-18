# EIKON LogicBuilder REST API + MCP wrapper

WebCTRL is a trademark of Automated Logic Corporation. Any other trademarks mentioned herein are the property of their respective owners.

> **Work in progress — not considered ready for production use.** This project
> is under active development. APIs, DTOs, MCP tools, and file formats may
> change without notice. Test it against your own EIKON installation before
> relying on it for anything beyond development and experimentation.

A loopback REST API hosted inside EIKON LogicBuilder, plus a thin MCP server so
AI agents can inspect and edit the control program that is open in EIKON.

Validated against **EIKON 9.0.002, 10.0.002, and 11.0.002**
(LogicBuilder API add-ons 1.10.0 / 1.11.0 / 1.12.0; Temurin 17 / 21;
Groovy 3.0.9 / 3.0.17). The script plugin must be installed and enabled in
EIKON. Feature availability can depend on the installed LogicBuilder runtime;
`/v1/status` reports `eikonVersion` and `capabilities` (for example
`capabilities.certifiedGroups`). Certified group endpoints return
`501 certified_groups_unsupported` when the runtime lacks that support.

## What works

- Read status, type catalog, program, logic, microblocks, wires, figures, labels
- Read/update program settings and create new programs; read, write, and delete
  program data blobs, general properties, and translations; read and update
  program/microblock protocol mappings
- Read the current editor selection and best-effort property-editor target;
  set or clear the selection
- Inspect live microblock-type/microblock property metadata and run atomic
  bulk property updates
- Read/reorder root or nested custom-logic edit order, including Improved Edit
  Order fields and groups
- Read a derived program netlist: nets, labels, pins, nested custom logic,
  unresolved endpoints, and one-scan execution order (`json`, `markdown`, `ssa`)
- Append microblocks, place them, edit properties/reference names, delete them
- Search and replace text (literal or regex) across microblock properties,
  labels, text figures, and custom inner logic
- Append and route wires, and replace a wire's orthogonal path
- Add/update/delete text, shape, point, and image figures (including patterns,
  text direction/transparency/glyph set, geometry updates, and figure order);
  add/rename/move/delete labels and set label direction
- Inspect/edit custom microblock inner logic, refresh custom shapes, export
  symbols, duplicate logic, and delete multiple items in one action
- Inspect/update RNET menu order and screen options; inspect/edit graphic
  properties; create/update/remove regular groups and, when supported,
  certified groups
- Render the current logic to a cropped PNG
- Validate, save/save-as, undo, redo
- Run EIKON's simulator: compile, set sample values, step/run/stop/settings/end
- MCP stdio wrapper with typed tools; PNG returned as MCP image content
- Token-authenticated, loopback-only transport with per-request audit log

Not covered yet: permission changes and control-program lock/unlock editing
(intentionally deferred), other EIKON apps (SiteBuilder, ViewBuilder,
EquipmentBuilder), WebCTRL server data, arbitrary Groovy execution, and EIKON
UI-only operations such as opening/closing windows or viewport screenshots.

## Files

| Path | Purpose |
|---|---|
| `eikon-rest-server.logic-script` | Groovy script started inside EIKON; hosts the REST server |
| `config.example.json` | Reference copy of the built-in defaults; the script writes its inline defaults, not this file |
| `docs/microblock-reference.md` | Generated type-ID/property reference for agents and humans |
| `docs/ocl-reference.md` | Full OCL language reference converted from EIKON help |
| `docs/api-internals.md` | DTO shapes, addressing, undo, simulation, errors, and concurrency |
| `skills/` | Canonical task-oriented workflow skill documents (`<name>/SKILL.md`) for agents using the MCP server |
| `tools/build_microblock_reference.py` | Regenerates the microblock reference from the installed EIKON help |
| `tools/build_ocl_reference.py` | Regenerates the OCL reference from the installed EIKON help |
| `mcp/` | Python MCP stdio server (`uv` project) |
| `mcp/src/eikon_mcp/data/` | Copies of `docs/*.md`, `skills/*/SKILL.md`, and generated `microblocks.json` bundled with the MCP package |
| `mcp/tests/` | Standard-library unit tests and opt-in live EIKON integration test |

## Quick start

### 0. Clone the repository

```bash
git clone https://github.com/automatic-controls/eikon-rest-api.git
cd eikon-rest-api
```

The steps below assume the repository root as the working directory.

### 1. Start the EIKON-side API

In EIKON:

1. Open the control program to expose.
2. `Tools | Scripts | New`.
3. Paste the contents of `eikon-rest-server.logic-script`.
4. Click **Execute**.

The script starts the HTTP server, writes a handshake file, prints the endpoint,
and returns. The server remains alive while EIKON remains open.

Handshake location (default):

```text
%LOCALAPPDATA%\EikonRestApi\handshake.json
```

Override the directory with `EIKON_API_HOME`. The script creates
`config.json` next to the handshake on first run.

 > The script plugin must be installed/enabled in EIKON. If new `.logic-script`
 > files do not appear in the Scripts menu, add the file through the EIKON script
 > editor or register it in `logic.scripts` and restart EIKON.

### 2. Run as a dedicated CLI server (optional)

The CLI mode creates a **new** control program, runs the script, and normally
exits immediately. With the default `"cliMode": "server"` the script blocks
until `POST /v1/shutdown`, keeping the API alive:

```bat
EIKON.exe --script "C:\path\to\eikon-rest-server.logic-script" "C:\path\to\out.equipment"
```

Use this only on a dedicated interactive Windows desktop session; EIKON is a
GUI application and does not run as a Windows service.

### 3. Connect the MCP wrapper

```bash
cd mcp
uv sync
uv run eikon-mcp
```

Example MCP client entry (stdio):

```json
{
  "mcpServers": {
    "eikon": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "C:/path/to/eikon-rest-api/mcp",
        "eikon-mcp"
      ],
      "env": {
        "EIKON_HANDSHAKE": "C:/Users/YOU/AppData/Local/EikonRestApi/handshake.json"
      }
    }
  }
}
```

If your client launches the process with `cwd` set to `mcp/`, use
`"args": ["run", "eikon-mcp"]`. Otherwise, replace
`C:/path/to/eikon-rest-api` in the example with your clone directory.

The wrapper reads the handshake on each request, so restarting the EIKON-side
server does not require restarting the MCP process.

## Configuration

`%LOCALAPPDATA%\EikonRestApi\config.json`:

| Key | Default | Meaning |
|---|---|---|
| `bindHost` | `127.0.0.1` | Must resolve to a loopback address; non-loopback values are rejected at startup |
| `port` | `0` | `0` selects an ephemeral port |
| `maxBodyBytes` | `1048576` | Request body cap |
| `actionTimeoutSeconds` | `120` | EIKON action timeout |
| `useEdt` | `true` | Marshal mutations to the Swing EDT |
| `cropPadding` | `8` | PNG crop padding |
| `maxImagePixels` | `16000000` | Hard pre-render page pixel cap (also enforced when `crop=false`); oversized content returns `400 image_too_large` |
| `allowSaveAs` | `true` | Allow `POST /v1/save` with a path |
| `allowedRoots` | `[]` | Optional filesystem roots allowed for `startupFile`, program open, save-as, symbol import, and symbol export; empty means unrestricted |
| `cliMode` | `server` | `server` blocks in `--script` mode; `oneshot` returns |
| `startupFile` | `null` | Optional control-program path opened at startup; useful for CLI tests |
| `audit` | `true` | Append JSONL request audit; `audit.jsonl` and `server.log` rotate at 5 MiB |

## REST API

All endpoints except `/health` require:

```http
Authorization: Bearer <token from handshake.json>
```

The server rejects non-loopback connections, browser `Origin` headers, and
unexpected `Host` headers. The `Authorization` scheme is matched
case-insensitively.

Scoped endpoints accept `scope=root`, `scope=active`, or
`scope=root/<custom-ref>[/<embedded-ref>...]` for a custom microblock's inner
logic. `root` is the default unless noted; `/v1/selection` defaults to `active`
in the server (the MCP wrapper defaults selection to `active` and other scoped
tools to `root`).

| Method | Path | Meaning |
|---|---|---|
| GET | `/health` | Unauthenticated liveness |
| GET | `/v1/status` | Mode, EIKON version/capabilities, active file, counts, undo/redo state |
| GET | `/v1/types?scope=...` | Microblock type ids allowed in the scope |
| GET/PATCH/PUT | `/v1/program/settings` | Program metadata/settings; `title` is read-only |
| POST | `/v1/program/new` | Create a new program, closing the active document (`saveCurrent`/`discardCurrent`, initial settings) |
| GET | `/v1/program/documents` | Open/active documents and modified state |
| POST | `/v1/program/open` | Open one file, closing the active document first (saves it if modified) |
| POST | `/v1/program/close` | Close the active document (saves it if modified by default, or discard) |
| GET | `/v1/program?includeProperties=false&limit=&offset=&summary=` | Program + root logic; paging/summary |
| GET | `/v1/program/data` | List program data blob names |
| GET/PUT/POST/DELETE | `/v1/program/data/{name}` | Read/write/delete a base64 data blob |
| GET/PUT/PATCH | `/v1/program/general-properties` | Read or set/clear general properties (null clears) |
| GET/POST/PUT/DELETE | `/v1/program/general-properties/{key}` | Read/set/delete one general property |
| GET | `/v1/program/translations` | List locales with translations |
| GET/PUT/POST/DELETE | `/v1/program/translations/{locale}` | Read/save/delete locale translations |
| GET/PATCH/PUT | `/v1/program/protocol-mapping?protocol=lon&option=program%20id\|self%20doc%20string` | Program-level LON mapping |
| GET/PUT/POST | `/v1/program/rnet-menu-order` | RNET menu order, show-first timing, and screen options |
| GET/PATCH/PUT | `/v1/program/graphic-properties` | Program graphic comments/properties |
| GET/POST | `/v1/groups` | Read groups or create a regular/certified group (certified requires runtime support) |
| POST | `/v1/groups/ungroup` | Remove regular/certified/all groups intersecting items (certified requires runtime support) |
| PATCH/PUT | `/v1/groups/certified` | Replace regulations on one certified group (requires runtime support) |
| GET | `/v1/logic?scope=...&includeProperties=false&limit=&offset=&summary=` | Logic snapshot; paging/summary |
| POST | `/v1/logic/delete` | Delete listed items in one action |
| POST | `/v1/logic/duplicate` | Duplicate items/selection/all logic via `.logicsymbol` |
| GET/POST | `/v1/selection?scope=...&includeProperties=false` | Read, set, or clear editor selection and property-editor target |
| POST | `/v1/find` | Literal/regex search across microblock properties, labels, text figures, custom inner logic |
| POST | `/v1/replace` | Preview or apply literal/regex replacements with validation/rollback |
| GET | `/v1/program/netlist?format=json\|markdown\|ssa&scope=...&includeProperties=false&summary=false` | Connectivity graph, labels, execution order, unresolved endpoints (`summary=true` requires `format=json`) |
| GET | `/v1/program/edit-order?includeFields=true&includeProperties=false&includeItems=true&scope=...` | Edit order and Improved Edit Order fields |
| PUT/POST | `/v1/program/edit-order` | Replace the complete ordered microblock list |
| POST | `/v1/program/edit-order/move` | Move one microblock by position or direction |
| POST | `/v1/layout/move` | Move multiple blocks/figures/labels in one action, staging labels |
| GET | `/v1/program/edit-order/groups` | Persisted Improved Edit Order groups |
| PUT/POST | `/v1/program/edit-order/groups` | Replace group assignments |
| GET | `/v1/microblock-types/{typeId}/properties?scope=...` | Live property metadata for a microblock type |
| GET | `/v1/microblocks/{id}` | One microblock with properties/receptacles |
| GET | `/v1/microblocks/{id}/properties` | Live property metadata/values for one microblock |
| GET | `/v1/microblocks/{id}/logic` | Inner logic of a custom microblock |
| POST | `/v1/microblocks/{id}/refresh` | Refresh a custom microblock's shape/receptacles |
| GET/PATCH/PUT | `/v1/microblocks/{id}/graphic-properties` | Read/update microblock graphic properties |
| GET/PATCH/PUT | `/v1/microblocks/{id}/protocol-mapping?protocol=n2\|modbus\|lon` | Microblock protocol mapping |
| POST | `/v1/microblocks` | `{type,x?,y?,referenceName?,properties?}` append/place/configure |
| PATCH | `/v1/microblocks/{id}` | `{referenceName,x,y,rerouteWires,properties}` |
| DELETE | `/v1/microblocks/{id}` | Delete |
| POST | `/v1/properties/bulk` | Atomic/non-atomic bulk property updates (`updates` or `microblocks`+`properties`) |
| POST | `/v1/wires` | `{from:{microblock,receptacle},to:{...},wireType?}` |
| GET/PATCH/PUT/DELETE | `/v1/wires/{id}` | Read/update orthogonal path/delete a wire |
| GET/PUT/POST | `/v1/figures/order?scope=...` | Read figure paint order or reorder/move figures |
| POST | `/v1/figures?scope=...` | `{type,x?,y?,...}` add text/shape/point/image figure |
| GET/PATCH/PUT/DELETE | `/v1/figures/{id}` | Read/update geometry/style/patterns/delete a figure |
| POST | `/v1/symbols` | `{path,x?,y?}` import a `.logicsymbol` |
| POST | `/v1/symbols/export` | `{path,overwrite?,includePreviewImage?,selectedOnly?}` export a `.logicsymbol` |
| POST | `/v1/labels` | `{name,x?,y?,input?}` add label (name required) |
| GET/PATCH/PUT/DELETE | `/v1/labels/{id}` | Read/rename/move/input direction/delete a label |
| GET | `/v1/image?scope=...&crop=true&transparent=true&maxWidth=1200` | PNG |
| GET | `/v1/errors` | Validation errors/warnings |
| GET/POST | `/v1/validate` | Same validation rules/errors (POST accepts `{fatalOnly?}`) |
| GET | `/v1/simulation` | Simulation state, simulated time, output values |
| POST | `/v1/simulation/start` | `{stepEveryMs,oneStepMs,communicationsOk,startTime,autoStart}` |
| POST | `/v1/simulation/values` | Set sample values: `{microblock,property,value}` or `{values:[...]}` |
| POST | `/v1/simulation/step` | Execute one simulation step |
| POST | `/v1/simulation/run` | Start continuous simulation |
| POST | `/v1/simulation/stop` | Pause continuous simulation |
| POST | `/v1/simulation/end` | Dispose the simulator |
| POST | `/v1/simulation/settings` | Change timing/communications/start-time settings |
| POST | `/v1/save` | `{}` current file or `{path}` save-as |
| POST | `/v1/undo`, `/v1/redo` | Undo/redo |
| POST | `/v1/shutdown` | Stop the API server |

Microblock ids are the numeric `uniqueId` or the reference name. Reference
names are case-insensitive, stored lower-case by EIKON, and unique; they are
1-40 characters, cannot start with a digit, and use only letters, digits, `_`,
or `-`. Wires, figures, and labels use their reference names (numeric list
index is also accepted; labels also accept their display name).

### Examples

```bash
TOKEN=$(jq -r .token "$LOCALAPPDATA/EikonRestApi/handshake.json")
PORT=$(jq -r .port "$LOCALAPPDATA/EikonRestApi/handshake.json")
API="http://127.0.0.1:$PORT"
AUTH="Authorization: Bearer $TOKEN"

curl -H "$AUTH" "$API/v1/status"
curl -X POST -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"type":"bbi","x":40,"y":40,"properties":{"reference name":"oat"}}' \
  "$API/v1/microblocks"
curl -X POST -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"type":"bbo","x":280,"y":40,"properties":{"reference name":"bo"}}' \
  "$API/v1/microblocks"
curl -X POST -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"from":{"microblock":"oat","receptacle":"8"},"to":{"microblock":"bo","receptacle":"8"}}' \
  "$API/v1/wires"

# Simulate: initialize, set a sample value, execute one step
curl -X POST -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"stepEveryMs":1000,"oneStepMs":60000}' "$API/v1/simulation/start"
curl -X POST -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"microblock":"oat","property":"simulation value","value":true}' \
  "$API/v1/simulation/values"
curl -X POST -H "$AUTH" -H 'Content-Type: application/json' -d '{}' \
  "$API/v1/simulation/step"

# OCL programs are written to the "ocl text" property
curl -X POST -H "$AUTH" -H 'Content-Type: application/json' -d @ocl.json \
  "$API/v1/microblocks"

curl -H "$AUTH" "$API/v1/image?maxWidth=1200" > program.png
```

OCL example (`ocl.json`):

```json
{
  "type": "ocl",
  "x": 40,
  "y": 160,
  "properties": {
    "reference name": "ocl1",
    "ocl text": "TITLE OCL1\nDOUTPUT OUT1\n\nOUT1 = ON\nEXITPROG"
  }
}
```

## MCP tools

`eikon_status`, `eikon_list_microblock_types`, `eikon_list_documents`,
`eikon_open_program`, `eikon_close_program`, `eikon_get_program`,
`eikon_get_program_settings`, `eikon_update_program_settings`,
`eikon_new_program`, `eikon_get_program_netlist`, `eikon_get_selection`,
`eikon_set_selection`, `eikon_get_logic`, `eikon_get_inner_logic`,
`eikon_refresh_microblock`, `eikon_get_microblock_type_properties`,
`eikon_get_microblock_properties`, `eikon_bulk_update_properties`,
`eikon_get_edit_order`, `eikon_set_edit_order`, `eikon_move_edit_order`,
`eikon_get_edit_order_groups`, `eikon_set_edit_order_groups`, `eikon_move_layout`,
`eikon_get_microblock`, `eikon_get_wire`, `eikon_update_wire`,
`eikon_get_figure`, `eikon_get_label`, `eikon_get_figure_order`,
`eikon_set_figure_order`, `eikon_find`, `eikon_replace`,
`eikon_add_microblock`, `eikon_update_microblock`,
`eikon_delete_microblock`, `eikon_connect`,
`eikon_delete_wire`, `eikon_add_figure`, `eikon_update_figure`,
`eikon_delete_figure`, `eikon_import_symbol`, `eikon_export_symbol`,
`eikon_duplicate_logic`, `eikon_delete_logic_items`, `eikon_add_label`,
`eikon_update_label`, `eikon_delete_label`, `eikon_get_rnet_menu_order`,
`eikon_set_rnet_menu_order`, `eikon_get_groups`, `eikon_create_group`,
`eikon_ungroup`, `eikon_update_certified_group`,
`eikon_get_program_graphic_properties`, `eikon_set_program_graphic_properties`,
`eikon_get_microblock_graphic_properties`,
`eikon_set_microblock_graphic_properties`,
`eikon_list_program_data`, `eikon_get_program_data`,
`eikon_set_program_data`, `eikon_delete_program_data`,
`eikon_get_general_properties`, `eikon_set_general_properties`,
`eikon_delete_general_property`, `eikon_list_translations`,
`eikon_get_translations`, `eikon_set_translations`,
`eikon_delete_translations`, `eikon_get_program_protocol_mapping`,
`eikon_set_program_protocol_mapping`,
`eikon_get_microblock_protocol_mapping`,
`eikon_set_microblock_protocol_mapping`, `eikon_render_png`, `eikon_save`,
`eikon_validate`, `eikon_simulation_status`, `eikon_simulation_start`,
`eikon_simulation_set_values`, `eikon_simulation_step`, `eikon_simulation_run`,
`eikon_simulation_stop`, `eikon_simulation_end`, `eikon_simulation_settings`,
`eikon_undo`, `eikon_redo`, `eikon_get_microblock_reference`,
`eikon_get_ocl_reference`, and `eikon_get_api_internals`.

`eikon_get_api_internals` returns section headings by default, a matching
section with `query=...`, or the full behavioral contract with `full=true`.
It covers runtime lifetime, auth, addressing, DTO schemas, mutation/undo
semantics, edit order, simulation state, image behavior, OCL, errors,
concurrency, and known gaps. The full Markdown is also exposed as
`eikon://api-internals`.

`eikon_simulation_start` compiles the current program into EIKON's simulator.
Set sample values with `eikon_simulation_set_values`, then call
`eikon_simulation_step` for one deterministic step or `eikon_simulation_run`
for continuous execution. Binary sample values must be `true`/`false`; a
Binary Input uses `simulation value`, while a Binary Parameter uses
`default value`. Stop continuous simulation before changing sample values or
stepping manually. `eikon_simulation_settings` can change timing,
communications, and the simulation start time (`start_time` ISO-8601 or
`start_time_millis` epoch milliseconds).

`eikon_get_microblock_reference` searches a static reference generated from
the EIKON 11.0.002 LogicBuilder script-plugin microblock help (179 type IDs,
names, and property names). Omit the query to list all types, or pass `bbi` /
`BACnet Binary Input` for one entry. Partial searches return `total`, `count`,
`offset`,
`limit`, and `truncated`; use `limit`/`offset` to page. The full Markdown is
also exposed as the MCP resource `eikon://microblock-reference`. `/v1/types`
remains authoritative for the currently open program/license.

`eikon_get_ocl_reference` searches the converted OCL language guide. The full
Markdown is exposed as `eikon://ocl-reference`. Use `query="functions"` or
`query="IF...THEN"` for a section, or `full=true` for the entire document.
The guide includes the EIKON help sample program. In EIKON 11.0.002,
quoted descriptions after `AINPUT`/`AOUTPUT` are parsed as additional
declaration names, so use comma-separated names and set descriptions
separately.

Regenerate the references after an EIKON upgrade by passing the installed
EIKON help files explicitly (no local install path is hardcoded):

```bash
python tools/build_microblock_reference.py --help-html <path/to/microblock-help.html>
uv run --with beautifulsoup4 python tools/build_ocl_reference.py --help-html <path/to/ocl-help.htm>
```

The generators write both `docs/` and the bundled copies in
`mcp/src/eikon_mcp/data/`. If you edit `docs/api-internals.md`, copy it to
`mcp/src/eikon_mcp/data/api-internals.md` as well so
`eikon_get_api_internals` serves the updated text. If you edit files under
`skills/`, copy them to `mcp/src/eikon_mcp/data/skills/` with the same layout
and restart the MCP process; the unit tests verify that the copies stay in sync
and that skill tool/resource references resolve.

`eikon_render_png` returns an MCP image content block. Mutating/delete tools
carry MCP behavioral annotations; clients may prompt for destructive calls.

`eikon_get_rnet_menu_order` / `eikon_set_rnet_menu_order` expose EIKON's RNET
sensor-menu configuration: the display order of RNET-capable microblocks (for
example `asvi`/`bsvi`), whether the first value shows for 10 seconds, and which
home/info/diagnostics/maintenance/alarm screen options are selected. This is a
display menu order, not the control program's execution order; changing it does
not change scan/execution order.

## Agent skills

Task-oriented workflow skills are bundled for agents that benefit from
procedural guidance beyond the server `instructions` and tool schemas. They are
exposed in two ways:

- As MCP prompts with the same names, for clients that display prompts.
- As MCP resources `eikon://skills/<name>`, plus the index `eikon://skills`.

Skill-aware filesystem clients can load the canonical files directly from
`skills/<name>/SKILL.md`.

| Skill | Use when |
|---|---|
| `eikon-control-program-editing` | General inspect/edit/validate/save workflows, scopes, addressing, undo limits, and recovery |
| `eikon-ocl-programming` | Writing or debugging OCL in a microblock's `ocl text` property |
| `eikon-wiring-and-layout` | Adding, wiring, moving, labeling, styling, or visually inspecting logic |
| `eikon-search-replace-and-refactor` | Literal/regex `find` and `replace`, including nested custom logic and validation rules |
| `eikon-simulation-testing` | Deterministic simulation, sample values, timers, and OCL behavior |
| `eikon-program-configuration` | Program settings/new, data, properties, translations, protocol mappings, RNET, graphic properties, groups, and selection |

All skills assume only the current LogicBuilder control program and reference
the MCP tool names and resources. They are workflow guidance;
`eikon_get_api_internals` remains the authoritative behavioral contract, and
`eikon_list_microblock_types` remains authoritative for the types available in
the current program and license. Restart the MCP process after changing bundled
skill files.

## Tests

The MCP wrapper has a standard-library `unittest` suite:

```powershell
cd mcp
.venv\Scripts\python -m unittest discover -s tests -v
```

The unit suite also validates the bundled skill documents: frontmatter,
canonical/bundled copy sync, referenced tool/resource names, and prompt/resource
registration.

The live EIKON tests are opt-in because they launch EIKON in CLI mode (the
suite has been run against EIKON 9.0.002, 10.0.002, and 11.0.002):

```powershell
$env:EIKON_EXE = "C:\path\to\WebCTRL\EIKON.exe"
.venv\Scripts\python -m unittest tests.test_live_edit_order -v
```

They create temporary EIKON API homes and exercise microblocks, wiring and wire
point edits, labels, all figure types with patterns/geometry/order, edit-order/
groups, layout moves, save/open/close/new, program settings, property metadata
and bulk updates, literal/regex find and replace, program data/general
properties/translations, custom inner logic, symbol export/import/duplication/
delete, RNET menu order, regular groups and certified groups when supported,
graphic properties, selection, validation fallback, image rendering,
protocol-mapping error paths, simulation
start/values/step/settings/run/stop/end, and shutdown. They do not modify a
user control program. One assertion
intentionally opens a corrupt `.equipment` file; EIKON may display an “Invalid
file” dialog during that test while the API verifies the failure and restores
the previous document.

## Agent/LLM usage notes

The MCP server sends these rules in its `instructions`; they are repeated here
for API-only callers. For multi-step tasks, use the matching skill prompt or
resource under `eikon://skills/<name>` (see [Agent skills](#agent-skills)). For
exact DTOs, addressing, undo, error, and simulation semantics, see
`docs/api-internals.md` or the `eikon://api-internals` resource.

- Only one control program is active. Use `eikon_list_documents`,
  `eikon_open_program`, and `eikon_close_program` for lifecycle changes. Opening
  a different file or creating a new program saves the current document by
  default; pass `discard_current=true` (open/new) or `discard=true` (close) only
  to discard it deliberately.
- This API operates on the **current LogicBuilder control program**, not the
  controller, SiteBuilder, ViewBuilder, or EIKON app-level actions.
- Use `includeProperties=false` for program/logic snapshots; fetch one
  microblock when you need its property values. Use `summary=true` when you
  only need counts and bounds; use `summary=false` with
  `includeProperties=false` plus `limit`/`offset` to page items on large
  programs. Netlist `summary=true` omits nodes/nets but keeps counts and
  execution order.
- Use `/v1/program/edit-order` (or the `eikon_*_edit_order` tools) to inspect
  and reorder execution/edit order. `editOrderFields` exposes the values shown
  by EIKON's Improved Edit Order window.
- Call `/v1/selection` (or `eikon_get_selection`) before interpreting a user's
  highlighted page region. It returns selected items, union bounds, and the
  visible property-editor target. If EIKON's property-editor state cannot be
  found, it falls back to the single focused selection and marks the result
  inferred.
- Use `/v1/program/netlist` to reason about connectivity and execution order.
  EIKON compiles microblocks into a **sequential, once-per-scan** execution
  order derived from their dependencies; `executionOrder` is the API's derived
  topological order (cycles produce a warning and partial order), and `ssa` is
  a one-scan view, not control-flow code. `unresolved` lists wire endpoints
  that did not attach to a pin, label, or T-junction.
- Scoped tools accept `root`, `active`, or
  `root/<custom-ref>[/<embedded-ref>...]` for nested custom logic. Inner logic
  has its own edit order, figures, groups, and searchable text.
- Microblocks can be addressed by unique id or reference name. Wires and
  figures use reference name or list index. Most model edits are one undo step;
  edit-order, edit-order-group, figure-order, and direct figure-geometry updates
  (rectangle/ellipse bounds, arc geometry, line/polygon points, image size)
  update the modified flag without adding an undo memento. Undo coverage for
  program metadata/data operations is also not uniform; snapshot state first
  when you need manual rollback.
- Moving a microblock with `eikon_update_microblock` reroutes attached wires by
  default; pass `reroute_wires=false` only for a deliberate raw move. Labels are
  not moved automatically; use `eikon_update_label`. Figures and labels are
  moved/edited with `eikon_update_figure` and `eikon_update_label`. Wire path
  edits via `eikon_update_wire` must keep the existing start/end points and use
  horizontal/vertical segments.
- Use `eikon_find` / `eikon_replace` for literal or regex search/replace across
  microblock properties, labels, text figures, and custom inner logic
  (`include_nested=true` by default). `eikon_replace` previews unless
  `apply=true`; regex replacement supports `$1` groups; validation failures
  (duplicate reference names, invalid label names, invalid regex/replacement)
  leave the program unchanged.
- Program title updates are not supported through settings; read `title` from
  `eikon_get_program_settings`. `suppress_logic_page` requires EIKON's
  permissions marker and may return `409 permissions_unavailable`.
- Permission edits and control-program lock/unlock are intentionally deferred
  and not exposed by the API or MCP tools yet.
- Placement and wire-route collisions return `409`; reposition the item or pick
  another route.
- Deleting a microblock removes its connections but can leave attached wires as
  dangling wires; inspect the logic and delete unwanted wires separately.
- Simulation runs a **temporary compiled copy**. For deterministic tests, set
  values and call `/v1/simulation/step`. Continuous `/run` values are transient;
  stop before changing values or stepping. Simulation is pinned to the program
  active at start, and simulation values use reference names.
- `/v1/simulation/run` uses the intervals already configured; call
  `/v1/simulation/settings` first if needed.
- OCL programs go in the `ocl text` property. OCL outputs update at `EXITPROG`
  and may require multiple steps. The transcribed sample program is in
  `docs/ocl-reference.md`.
- The static microblock reference is a lookup aid; `/v1/types` is authoritative
  for the current license/control-program type.
- `save` may block while EIKON displays its save progress dialog.

## Design notes / constraints

- **One undo step per API call, with edit-order exceptions.** The script uses
  EIKON's internal action/undo API so EIKON creates and closes a fresh undo
  scope around each request. EIKON's public edit-order and edit-order-group
  setters, direct figure-order list updates, and direct figure-geometry
  mutations update the modified flag without adding an undo memento, so
  `/v1/undo` does not revert them. Undo coverage for program settings/data,
  general properties, translations, protocol mappings, RNET menu order, and
  graphic properties is also not uniform; take a snapshot before relying on
  undo for those changes.
- **Simulation is separate from editing.** `POST /v1/simulation/start` uses
  EIKON's internal simulator APIs, which compile the program to a temporary
  `.equipment` file and run it in a simulated copy. Sample values are written
  to the simulated copy, not the control program. Read
  `outputs` from the status/step response; binary values are reported as
  `On`/`Off`. Call `/v1/simulation/end` to release the temporary file.
- **Do not reuse API wrappers outside an action.** Model wrapper objects
  (microblocks, wires, figures, labels) are valid only inside the action
  closure. Endpoints serialize DTOs inside the closure and re-resolve objects
  by id/name on the next request.
- **Threading.** EIKON's model is not thread-safe. Requests are serialized by a
  single action executor. `useEdt=true` marshals mutations to the EDT; save and
  undo/redo run off the EDT because EIKON's save progress dialog waits on the
  UI thread and must not be invoked from that thread. A request that times out
  with `504` cancels its queued action if it has not started; an action already
  running may still complete.
- **Save** uses EIKON's normal control-program save path and may show a
  progress dialog. In CLI `--script` mode the command-line save of the current
  (new) control program happens after shutdown; use `/v1/save` for explicit
  save-as.
- **Image** EIKON's image page includes the inclusive page rectangle, at least
  1001x1001 px; the API crops to content bounds, clipping to the page image and
  optionally scales. The configured `maxImagePixels` cap is computed from that
  same page rectangle (including negative-coordinate items) even when
  `crop=false`. `background` overrides `transparent`; otherwise
  `transparent=false` composites onto white.
- **Version coupling.** The script relies on EIKON's internal LogicBuilder
  extension API, which is not a formal public contract. Tested with EIKON
  9.0.002, 10.0.002, and 11.0.002. Feature availability can differ by runtime:
  check `/v1/status` `eikonVersion` and `capabilities`; certified group
  endpoints return `501 certified_groups_unsupported` when the installed
  runtime lacks that support. Re-test after upgrades.
- **Security.** The script is unsandboxed Groovy with the privileges of the
  EIKON process. The API must stay bound to loopback and the handshake token
  must be treated as a secret. Never expose this port directly to a network.
  `startupFile`, `open`, `save-as`, `symbols`, and `symbols/export` accept
  filesystem paths with the EIKON process's permissions; set `allowedRoots` to
  restrict them and consider `allowSaveAs=false` if save-as is not needed.
