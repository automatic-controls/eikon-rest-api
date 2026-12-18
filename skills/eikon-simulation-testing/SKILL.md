---
name: eikon-simulation-testing
description: "Use when compiling and testing a control program in EIKON's simulator through the EIKON MCP server, including deterministic stepping, sample values, timers, and OCL behavior."
---

# EIKON Simulation Testing

Simulation compiles the **current active control program** into a temporary copy for EIKON's simulator. It does not modify the program or execute it on a controller.

## 1. Confirm the program before starting

- Call `eikon_status` and, if needed, `eikon_validate`. Make sure the intended document is active; simulation is pinned to the program active at start.
- Close or switch programs only after calling `eikon_simulation_end`; start a fresh simulation after switching programs.
- Use `eikon_simulation_status` to inspect state, simulated time, and output values.

## 2. Configure and start

- Defaults are usually appropriate: `step_every_ms=1000`, `one_step_ms=60000`, `communications_ok=true`, `auto_start=false`.
- Only one simulation can be initialized at a time; calling `eikon_simulation_start` again returns `409 simulation_already_started`. Call `eikon_simulation_end` first when restarting.
- If timing, communications, or start time matters, call `eikon_simulation_settings` or pass values to `eikon_simulation_start`. Provide only one of `start_time` or `start_time_millis`.
- Prefer `auto_start=false` and explicit stepping for deterministic tests. `auto_start=true` starts continuous execution immediately.

## 3. Set sample values

1. Look up property names with `eikon_get_microblock_type_properties`, `eikon_get_microblock_properties`, or `eikon_get_microblock_reference`.
2. Call `eikon_simulation_set_values` with a non-empty list of `{microblock, property, value}` updates. `microblock` is a **reference name**, not a unique id.
3. Use the sample property name for the type—for example, a Binary Parameter uses `default value`, while a Binary Input uses `simulation value`. Binary values must be `true`/`false`.
4. Sample values must be set before the step that should observe them.

## 4. Step deterministically

- `eikon_simulation_step` executes exactly one step and returns current values; repeat steps and inspect `eikon_simulation_status`.
- OCL outputs update at `EXITPROG` and may require multiple steps after an input change.
- Timers and delayed logic advance by `one_step_ms` per step. Do not infer behavior from wall-clock sleeping; use steps.

## 5. Continuous runs and cleanup

- `eikon_simulation_run` starts continuous execution using the configured step intervals. Continuous values are live/transient.
- Call `eikon_simulation_stop` before changing values or stepping manually; stopping pauses the simulator without disposing it.
- Call `eikon_simulation_end` when finished or after a failure. It stops and disposes the simulator and deletes the temporary compiled file.
- If the active program changes, always end and restart the simulation rather than reusing it.
