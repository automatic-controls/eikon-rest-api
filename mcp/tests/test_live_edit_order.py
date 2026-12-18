from __future__ import annotations

import base64
import json
import os
import shutil
import struct
import subprocess
import tempfile
import time
import unittest
import urllib.error
import urllib.request
import zlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "eikon-rest-server.logic-script"


def _terminate_eikon_for_home(home: Path) -> None:
    if os.name != "nt":
        return
    command = (
        "$target=$env:EIKON_TEST_HOME; "
        "Get-CimInstance Win32_Process -Filter \"Name='EIKON.exe'\" | "
        "Where-Object { $_.CommandLine -and $_.CommandLine.Contains($target) } | "
        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force "
        "-ErrorAction SilentlyContinue }"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            env={**os.environ, "EIKON_TEST_HOME": str(home)},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15,
            check=False,
        )
    except Exception:
        pass


def _request(base: str, token: str, method: str, path: str, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        base + path,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def _request_raw(base: str, token: str, method: str, path: str):
    request = urllib.request.Request(
        base + path,
        data=None if method == "GET" else b"{}",
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.headers.get("Content-Type", ""), response.read()


def _tiny_png_b64() -> str:
    raw = b"\x00\xff\x00\x00\xff"

    def chunk(kind: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(kind + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )
    return base64.b64encode(png).decode("ascii")


def _start_eikon(home: Path, executable: str):
    (home / "config.json").write_text(
        json.dumps(
            {
                "bindHost": "127.0.0.1",
                "port": 0,
                "cliMode": "server",
                "audit": False,
                "useEdt": True,
            }
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["EIKON_API_HOME"] = str(home)
    process = subprocess.Popen(
        [
            executable,
            "--script",
            str(SCRIPT),
            str(home / "out.equipment"),
        ],
        cwd=str(Path(executable).parent),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        handshake = home / "handshake.json"
        deadline = time.time() + 90
        while not handshake.exists() and time.time() < deadline:
            if process.poll() is not None:
                raise AssertionError("EIKON exited before writing the handshake")
            time.sleep(0.5)
        if not handshake.exists():
            raise AssertionError("EIKON handshake was not written")
        data = json.loads(handshake.read_text(encoding="utf-8"))
        base = f"http://127.0.0.1:{int(data['port'])}"
        return process, base, str(data["token"])
    except Exception:
        try:
            process.kill()
            process.wait(timeout=10)
        except Exception:
            pass
        _terminate_eikon_for_home(home)
        raise


def _stop_eikon(process, home: Path, base: str | None, token: str | None) -> None:
    if base is not None and token is not None:
        try:
            _request(base, token, "POST", "/v1/shutdown")
        except Exception:
            pass
    try:
        process.wait(timeout=30)
    except Exception:
        try:
            process.kill()
            process.wait(timeout=10)
        except Exception:
            pass
    _terminate_eikon_for_home(home)


@unittest.skipUnless(
    os.name == "nt" and os.environ.get("EIKON_EXE"),
    "set EIKON_EXE to run the live EIKON integration test",
)
class LiveEditOrderTests(unittest.TestCase):
    def test_edit_order_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            (home / "config.json").write_text(
                json.dumps(
                    {
                        "bindHost": "127.0.0.1",
                        "port": 0,
                        "cliMode": "server",
                        "audit": False,
                        "useEdt": True,
                    }
                ),
                encoding="utf-8",
            )
            executable = os.environ["EIKON_EXE"]
            env = os.environ.copy()
            env["EIKON_API_HOME"] = str(home)
            process = subprocess.Popen(
                [
                    executable,
                    "--script",
                    str(SCRIPT),
                    str(home / "out.equipment"),
                ],
                cwd=str(Path(executable).parent),
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            data = None
            base = None
            token = None
            try:
                handshake = home / "handshake.json"
                deadline = time.time() + 90
                while not handshake.exists() and time.time() < deadline:
                    if process.poll() is not None:
                        self.fail("EIKON exited before writing the handshake")
                    time.sleep(0.5)
                self.assertTrue(handshake.exists(), "EIKON handshake was not written")

                data = json.loads(handshake.read_text(encoding="utf-8"))
                base = f"http://127.0.0.1:{int(data['port'])}"
                token = str(data["token"])

                _request(base, token, "POST", "/v1/microblocks", {
                    "type": "parb",
                    "x": 40,
                    "y": 40,
                    "properties": {"reference name": "eo_a"},
                })
                _request(base, token, "POST", "/v1/microblocks", {
                    "type": "bbo",
                    "x": 280,
                    "y": 40,
                    "properties": {"reference name": "eo_b"},
                })

                groups = _request(base, token, "GET", "/v1/program/edit-order/groups")
                self.assertFalse(groups["initialized"])
                groups = _request(
                    base,
                    token,
                    "PUT",
                    "/v1/program/edit-order/groups",
                    {"groups": {"A": ["eo_a"], "B": ["eo_b"]}},
                )
                self.assertEqual(groups["counts"]["groups"], 2)
                self.assertEqual(groups["counts"]["assigned"], 2)
                self.assertEqual(groups["unassigned"], [])

                wire = _request(
                    base,
                    token,
                    "POST",
                    "/v1/wires",
                    {
                        "from": {"microblock": "eo_a", "receptacle": 0},
                        "to": {"microblock": "eo_b", "receptacle": 0},
                    },
                )
                self.assertTrue(wire["referenceName"])

                initial = _request(base, token, "GET", "/v1/program/edit-order")
                self.assertEqual(initial["count"], 2)
                self.assertEqual(len(initial["order"]), 2)

                logic = _request(base, token, "GET", "/v1/logic")
                self.assertNotIn("properties", logic["microblocks"][0])
                with_properties = _request(
                    base, token, "GET", "/v1/logic?includeProperties=true"
                )
                self.assertIn("properties", with_properties["microblocks"][0])

                label_a = _request(base, token, "POST", "/v1/labels", {
                    "name": "SUPPLY",
                    "x": 40,
                    "y": 80,
                })
                label_b = _request(base, token, "POST", "/v1/labels", {
                    "name": "SUPPLY",
                    "x": 80,
                    "y": 80,
                })
                with self.assertRaises(urllib.error.HTTPError) as ambiguous:
                    _request(base, token, "GET", "/v1/labels/SUPPLY")
                self.assertEqual(ambiguous.exception.code, 409)

                figure = _request(base, token, "POST", "/v1/figures", {
                    "type": "text",
                    "x": 40,
                    "y": 120,
                    "text": "batch move",
                })
                batch = _request(base, token, "POST", "/v1/layout/move", {
                    "moves": [
                        {"kind": "microblock", "id": "eo_a", "x": 40, "y": 64},
                        {"kind": "microblock", "id": "eo_b", "x": 280, "y": 64},
                        {"kind": "figure", "id": figure["referenceName"], "x": 48, "y": 128},
                        {"kind": "label", "id": label_a["referenceName"], "x": 40, "y": 100},
                        {"kind": "label", "id": label_b["referenceName"], "x": 80, "y": 100},
                    ]
                })
                self.assertEqual(batch["count"], 5)
                moved_logic = _request(base, token, "GET", "/v1/logic")
                positions = {
                    item["referenceName"]: item["coordinates"]
                    for item in moved_logic["microblocks"]
                }
                self.assertEqual(positions["eo_a"], {"x": 40, "y": 64})
                self.assertEqual(positions["eo_b"], {"x": 280, "y": 64})

                with self.assertRaises(urllib.error.HTTPError) as bad_layout:
                    _request(base, token, "POST", "/v1/layout/move", {
                        "moves": [
                            {"kind": "microblock", "id": "eo_a", "x": 280, "y": 64}
                        ]
                    })
                self.assertEqual(bad_layout.exception.code, 409)
                after_bad = _request(base, token, "GET", "/v1/logic")
                self.assertEqual(
                    next(x for x in after_bad["microblocks"]
                         if x["referenceName"] == "eo_a")["coordinates"],
                    {"x": 40, "y": 64},
                )

                page = _request(base, token, "GET", "/v1/logic?limit=1&offset=1")
                self.assertEqual(len(page["microblocks"]), 1)
                self.assertEqual(page["counts"]["microblocks"], 2)
                self.assertTrue(page["pagination"]["hasMore"] is False)

                summary = _request(base, token, "GET", "/v1/logic?summary=true")
                self.assertNotIn("microblocks", summary)
                self.assertEqual(summary["counts"]["microblocks"], 2)

                netlist_summary = _request(
                    base, token, "GET", "/v1/program/netlist?summary=true"
                )
                self.assertEqual(netlist_summary["counts"]["nodes"], 2)
                self.assertNotIn("nodes", netlist_summary)

                with self.assertRaises(urllib.error.HTTPError) as invalid_figure:
                    _request(base, token, "POST", "/v1/figures", {
                        "type": "text",
                        "text": "bad",
                        "width": 10,
                    })
                self.assertEqual(invalid_figure.exception.code, 400)

                with self.assertRaises(urllib.error.HTTPError) as missing_type:
                    _request(base, token, "POST", "/v1/figures", {})
                self.assertEqual(missing_type.exception.code, 400)

                undo_before_bad_glyph = _request(
                    base, token, "GET", "/v1/status"
                )["undoSize"]
                with self.assertRaises(urllib.error.HTTPError) as bad_glyph:
                    _request(base, token, "POST", "/v1/figures", {
                        "type": "text",
                        "x": 120,
                        "y": 120,
                        "text": "bad glyph",
                        "glyphSet": "definitely-not-a-glyph",
                    })
                self.assertEqual(bad_glyph.exception.code, 400)
                self.assertEqual(
                    _request(base, token, "GET", "/v1/status")["undoSize"],
                    undo_before_bad_glyph,
                )

                with self.assertRaises(urllib.error.HTTPError) as bad_moves:
                    _request(base, token, "POST", "/v1/layout/move", {"moves": "x"})
                self.assertEqual(bad_moves.exception.code, 400)

                round_tripped = _request(
                    base,
                    token,
                    "PUT",
                    "/v1/program/edit-order",
                    {"order": initial["order"]},
                )
                self.assertEqual(
                    [item["referenceName"] for item in round_tripped["order"]],
                    [item["referenceName"] for item in initial["order"]],
                )

                changed = _request(
                    base,
                    token,
                    "PUT",
                    "/v1/program/edit-order",
                    {"order": ["eo_b", "eo_a"]},
                )
                self.assertEqual(
                    [item["referenceName"] for item in changed["order"]],
                    ["eo_b", "eo_a"],
                )

                moved = _request(
                    base,
                    token,
                    "POST",
                    "/v1/program/edit-order/move",
                    {"microblock": "eo_a", "direction": "top"},
                )
                self.assertEqual(
                    [item["referenceName"] for item in moved["order"]],
                    ["eo_a", "eo_b"],
                )

                a_file = home / "A.equipment"
                b_file = home / "B.equipment"
                _request(base, token, "POST", "/v1/save", {"path": str(a_file)})
                shutil.copy2(a_file, b_file)
                bad_file = home / "bad.equipment"
                bad_file.write_text("not an equipment file", encoding="utf-8")
                with self.assertRaises(urllib.error.HTTPError) as bad_open:
                    _request(
                        base,
                        token,
                        "POST",
                        "/v1/program/open",
                        {"path": str(bad_file)},
                    )
                self.assertEqual(bad_open.exception.code, 500)
                self.assertEqual(
                    Path(_request(base, token, "GET", "/v1/status")["file"]).resolve(),
                    a_file.resolve(),
                )
                _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks",
                    {
                        "type": "parb",
                        "x": 520,
                        "y": 64,
                        "properties": {"reference name": "doc_modified"},
                    },
                )
                with self.assertRaises(urllib.error.HTTPError) as unsaved_open:
                    _request(
                        base,
                        token,
                        "POST",
                        "/v1/program/open",
                        {"path": str(b_file), "saveCurrent": False},
                    )
                self.assertEqual(unsaved_open.exception.code, 409)
                self.assertEqual(
                    Path(_request(base, token, "GET", "/v1/status")["file"]).resolve(),
                    a_file.resolve(),
                )

                opened_b = _request(
                    base, token, "POST", "/v1/program/open", {"path": str(b_file)}
                )
                self.assertTrue(opened_b["opened"])
                self.assertEqual(Path(opened_b["file"]).resolve(), b_file.resolve())
                docs = _request(base, token, "GET", "/v1/program/documents")
                self.assertEqual(docs["count"], 1)
                self.assertTrue(docs["documents"][0]["active"])

                unchanged = _request(
                    base, token, "POST", "/v1/program/open", {"path": str(b_file)}
                )
                self.assertFalse(unchanged["opened"])
                self.assertTrue(unchanged["unchanged"])

                closed = _request(base, token, "POST", "/v1/program/close", {"save": True})
                self.assertTrue(closed["closed"])
                no_doc_status = _request(base, token, "GET", "/v1/status")
                self.assertFalse(no_doc_status["activeControlProgram"])
                self.assertEqual(no_doc_status["counts"]["microblocks"], 0)
                docs = _request(base, token, "GET", "/v1/program/documents")
                self.assertEqual(docs["count"], 0)
                self.assertIsNone(docs["activeFile"])

                opened_a = _request(
                    base, token, "POST", "/v1/program/open", {"path": str(a_file)}
                )
                self.assertTrue(opened_a["opened"])
                self.assertEqual(Path(opened_a["file"]).resolve(), a_file.resolve())
                self.assertEqual(
                    _request(base, token, "GET", "/v1/status")["counts"]["microblocks"], 3
                )

                _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks",
                    {
                        "type": "parb",
                        "x": 600,
                        "y": 64,
                        "properties": {"reference name": "doc_discarded"},
                    },
                )
                discarded = _request(
                    base, token, "POST", "/v1/program/close", {"discard": True}
                )
                self.assertTrue(discarded["closed"])
                self.assertFalse(discarded["saved"])
                _request(base, token, "POST", "/v1/program/open", {"path": str(a_file)})
                self.assertEqual(
                    _request(base, token, "GET", "/v1/status")["counts"]["microblocks"], 3
                )

                _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks",
                    {
                        "type": "parb",
                        "x": 680,
                        "y": 64,
                        "properties": {"reference name": "doc_open_discarded"},
                    },
                )
                opened_discard = _request(
                    base,
                    token,
                    "POST",
                    "/v1/program/open",
                    {"path": str(b_file), "discardCurrent": True},
                )
                self.assertTrue(opened_discard["opened"])
                self.assertEqual(
                    Path(opened_discard["file"]).resolve(), b_file.resolve()
                )
                _request(base, token, "POST", "/v1/program/close", {"save": True})
                _request(base, token, "POST", "/v1/program/open", {"path": str(a_file)})
                self.assertEqual(
                    _request(base, token, "GET", "/v1/status")["counts"]["microblocks"], 3
                )

                # Extended feature smoke checks on the reopened program.
                settings = _request(base, token, "GET", "/v1/program/settings")
                self.assertIn("availableEquipmentClassifications", settings)
                updated_settings = _request(
                    base,
                    token,
                    "PATCH",
                    "/v1/program/settings",
                    {"description": "live extended", "executionRate": 250},
                )
                self.assertEqual(updated_settings["description"], "live extended")
                self.assertEqual(updated_settings["executionRate"], 250)

                bulk = _request(
                    base,
                    token,
                    "POST",
                    "/v1/properties/bulk",
                    {
                        "updates": [
                            {
                                "microblock": "eo_b",
                                "property": "display name",
                                "value": "Live B",
                            }
                        ]
                    },
                )
                self.assertEqual(bulk["summary"]["updated"], 1)
                found = _request(base, token, "POST", "/v1/find", {"query": "SUPPLY"})
                self.assertGreaterEqual(found["count"], 1)
                preview = _request(
                    base,
                    token,
                    "POST",
                    "/v1/replace",
                    {"query": "SUPPLY", "replacement": "POWER"},
                )
                self.assertFalse(preview["applied"])
                duplicate_preview = _request(
                    base,
                    token,
                    "POST",
                    "/v1/replace",
                    {"query": "eo_a", "replacement": "eo_b"},
                )
                self.assertFalse(duplicate_preview["applied"])
                self.assertIn(
                    "duplicate_reference_name",
                    [error["code"] for error in duplicate_preview["errors"]],
                )

                data_name = "live_blob"
                _request(
                    base,
                    token,
                    "PUT",
                    f"/v1/program/data/{data_name}",
                    {"data": "aGVsbG8="},
                )
                data_item = _request(
                    base, token, "GET", f"/v1/program/data/{data_name}"
                )
                self.assertEqual(data_item["data"], "aGVsbG8=")
                _request(base, token, "DELETE", f"/v1/program/data/{data_name}")
                with self.assertRaises(urllib.error.HTTPError) as reserved_data:
                    _request(
                        base,
                        token,
                        "PUT",
                        "/v1/program/data/EditOrder",
                        {"data": "e30="},
                    )
                self.assertEqual(reserved_data.exception.code, 400)

                _request(
                    base,
                    token,
                    "PUT",
                    "/v1/program/general-properties",
                    {"properties": {"live.key": "value"}},
                )
                general = _request(
                    base, token, "GET", "/v1/program/general-properties"
                )
                self.assertEqual(general["properties"]["live.key"], "value")
                _request(
                    base,
                    token,
                    "DELETE",
                    "/v1/program/general-properties/live.key",
                )
                _request(
                    base,
                    token,
                    "PUT",
                    "/v1/program/translations/fr",
                    {"translations": {"Hello": "Bonjour"}},
                )
                translation = _request(
                    base, token, "GET", "/v1/program/translations/fr"
                )
                self.assertEqual(translation["translations"]["Hello"], "Bonjour")
                _request(base, token, "DELETE", "/v1/program/translations/fr")

                custom = _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks",
                    {
                        "type": "custom",
                        "x": 700,
                        "y": 40,
                        "referenceName": "eo_custom",
                    },
                )
                self.assertTrue(custom["custom"])
                _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks?scope=root/eo_custom",
                    {
                        "type": "and",
                        "x": 20,
                        "y": 20,
                        "referenceName": "eo_inner_and",
                    },
                )
                inner = _request(
                    base, token, "GET", "/v1/microblocks/eo_custom/logic"
                )
                self.assertEqual(inner["counts"]["microblocks"], 1)
                inner_metadata = _request(
                    base,
                    token,
                    "GET",
                    "/v1/microblocks/eo_inner_and/properties"
                    "?scope=root%2Feo_custom",
                )
                self.assertGreaterEqual(inner_metadata["count"], 1)
                type_metadata = _request(
                    base,
                    token,
                    "GET",
                    "/v1/microblock-types/and/properties"
                    "?scope=root%2Feo_custom",
                )
                self.assertGreaterEqual(type_metadata["count"], 1)
                with self.assertRaises(urllib.error.HTTPError) as inner_graphic:
                    _request(
                        base,
                        token,
                        "GET",
                        "/v1/microblocks/eo_inner_and/graphic-properties"
                        "?scope=root%2Feo_custom",
                    )
                self.assertEqual(inner_graphic.exception.code, 409)
                inner_order = _request(
                    base,
                    token,
                    "GET",
                    "/v1/program/edit-order?scope=root/eo_custom",
                )
                self.assertEqual(inner_order["count"], 1)
                inner_netlist = _request(
                    base,
                    token,
                    "GET",
                    "/v1/program/netlist?scope=root/eo_custom",
                )
                self.assertEqual(inner_netlist["scope"], "root/eo_custom")
                refreshed = _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks/eo_custom/refresh",
                    {},
                )
                self.assertTrue(refreshed["refreshed"])

                graphic_properties = _request(
                    base,
                    token,
                    "GET",
                    "/v1/microblocks/eo_b/graphic-properties",
                )
                graphic_target = graphic_properties["properties"][0]
                original_selected = graphic_target["selected"]
                original_comment = graphic_target["comment"]
                selector = (
                    {"gql": graphic_target["gql"]}
                    if graphic_target.get("gql")
                    else {"path": graphic_target["path"]}
                )
                updated_graphic = _request(
                    base,
                    token,
                    "PATCH",
                    "/v1/microblocks/eo_b/graphic-properties",
                    {
                        "properties": [
                            {
                                **selector,
                                "comment": "live note",
                                "selected": True,
                            }
                        ]
                    },
                )
                matched_graphic = next(
                    prop
                    for prop in updated_graphic["properties"]
                    if prop["path"] == graphic_target["path"]
                )
                self.assertTrue(matched_graphic["selected"])
                self.assertEqual(matched_graphic["comment"], "live note")
                restored_graphic = _request(
                    base,
                    token,
                    "PATCH",
                    "/v1/microblocks/eo_b/graphic-properties",
                    {
                        "properties": [
                            {
                                **selector,
                                "comment": original_comment,
                                "selected": original_selected,
                            }
                        ]
                    },
                )
                restored_prop = next(
                    prop
                    for prop in restored_graphic["properties"]
                    if prop["path"] == graphic_target["path"]
                )
                self.assertEqual(restored_prop["selected"], original_selected)
                self.assertEqual(restored_prop["comment"], original_comment)
                exported_path = home / "live-export.logicsymbol"
                exported = _request(
                    base,
                    token,
                    "POST",
                    "/v1/symbols/export",
                    {"path": str(exported_path)},
                )
                self.assertTrue(exported_path.exists())
                self.assertGreater(exported["size"], 0)
                duplicated = _request(
                    base,
                    token,
                    "POST",
                    "/v1/logic/duplicate",
                    {"items": [{"kind": "microblock", "id": "eo_b"}]},
                )
                self.assertTrue(duplicated["duplicated"])
                self.assertTrue(duplicated["microblocks"])
                _request(
                    base,
                    token,
                    "POST",
                    "/v1/logic/delete",
                    {
                        "items": [
                            {
                                "kind": "microblock",
                                "id": duplicated["microblocks"][0]["id"],
                            }
                        ]
                    },
                )
                self.assertEqual(
                    _request(base, token, "GET", "/v1/groups")["count"], 0
                )
                self.assertIn(
                    "comments",
                    _request(
                        base, token, "GET", "/v1/program/graphic-properties"
                    ),
                )
                figure_order = _request(base, token, "GET", "/v1/figures/order")
                self.assertEqual(figure_order["count"], 1)
                reordered_figures = _request(
                    base,
                    token,
                    "PUT",
                    "/v1/figures/order",
                    {"order": [0]},
                )
                self.assertEqual(reordered_figures["order"], figure_order["order"])
                with self.assertRaises(urllib.error.HTTPError) as mixed_order:
                    _request(
                        base,
                        token,
                        "PUT",
                        "/v1/figures/order",
                        {"order": [0], "figure": 0, "action": "front"},
                    )
                self.assertEqual(mixed_order.exception.code, 400)
                with self.assertRaises(urllib.error.HTTPError) as missing_delete_items:
                    _request(base, token, "POST", "/v1/logic/delete", {})
                self.assertEqual(missing_delete_items.exception.code, 400)
            finally:
                if data is not None and base is not None and token is not None:
                    try:
                        _request(base, token, "POST", "/v1/shutdown")
                    except Exception:
                        pass
                try:
                    process.wait(timeout=30)
                except Exception:
                    try:
                        process.kill()
                        process.wait(timeout=10)
                    except Exception:
                        pass
                _terminate_eikon_for_home(home)


    def test_new_feature_api_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            process, base, token = _start_eikon(
                home, os.environ["EIKON_EXE"]
            )
            try:
                def expect_error(method, path, status, body=None):
                    with self.assertRaises(urllib.error.HTTPError) as caught:
                        _request(base, token, method, path, body)
                    self.assertEqual(
                        caught.exception.code, status, f"{method} {path}"
                    )

                status = _request(base, token, "GET", "/v1/status")
                self.assertTrue(status["activeControlProgram"])
                self.assertTrue(status.get("eikonVersion"))
                self.assertIn("certifiedGroups", status.get("capabilities", {}))
                certified_supported = bool(status["capabilities"]["certifiedGroups"])
                major_version = int(status["eikonVersion"].split(".")[0])
                if major_version >= 11:
                    self.assertTrue(
                        certified_supported,
                        f"eikonVersion={status['eikonVersion']}",
                    )
                types = _request(base, token, "GET", "/v1/types")
                type_ids = {item["id"] for item in types["types"]}
                self.assertTrue({"parb", "bbo", "asvi", "and", "or"} <= type_ids)

                settings = _request(base, token, "GET", "/v1/program/settings")
                self.assertIn("availableEquipmentClassifications", settings)
                class_names = [
                    item["name"]
                    for item in settings["availableEquipmentClassifications"]
                    if item.get("name")
                ]
                target_class = (
                    "uni"
                    if "uni" in class_names
                    else next(
                        (
                            name
                            for name in class_names
                            if name != settings.get("equipmentClassification")
                        ),
                        None,
                    )
                )
                settings_update = {
                    "metric": True,
                    "useUnitaryNaming": True,
                }
                if target_class is not None:
                    settings_update["equipmentClassification"] = target_class
                updated_settings = _request(
                    base,
                    token,
                    "PATCH",
                    "/v1/program/settings",
                    settings_update,
                )
                self.assertTrue(updated_settings["metric"])
                self.assertTrue(updated_settings["useUnitaryNaming"])
                if target_class is not None:
                    self.assertEqual(
                        updated_settings["equipmentClassification"], target_class
                    )
                icon_name = next(
                    (
                        item["imageName"]
                        for item in settings["availableIcons"]
                        if item.get("imageName")
                    ),
                    None,
                )
                if icon_name is not None:
                    with_icon = _request(
                        base,
                        token,
                        "PATCH",
                        "/v1/program/settings",
                        {"alternateIcon": icon_name},
                    )
                    self.assertEqual(
                        (with_icon.get("alternateIcon") or {}).get("imageName"),
                        icon_name,
                    )
                    cleared_icon = _request(
                        base,
                        token,
                        "PATCH",
                        "/v1/program/settings",
                        {"alternateIcon": "none"},
                    )
                    self.assertIsNone(cleared_icon["alternateIcon"])
                expect_error(
                    "PATCH",
                    "/v1/program/settings",
                    400,
                    {"alternateIcon": "not-a-real-icon"},
                )
                expect_error(
                    "PATCH",
                    "/v1/program/settings",
                    400,
                    {"equipmentClassification": "not-a-real-class"},
                )

                program_graphics = _request(
                    base, token, "GET", "/v1/program/graphic-properties"
                )
                original_comments = program_graphics.get("comments")
                changed_comments = _request(
                    base,
                    token,
                    "PATCH",
                    "/v1/program/graphic-properties",
                    {"comments": "probe comments"},
                )
                self.assertEqual(changed_comments["comments"], "probe comments")
                restored_comments = _request(
                    base,
                    token,
                    "PATCH",
                    "/v1/program/graphic-properties",
                    {"comments": original_comments},
                )
                self.assertEqual(restored_comments["comments"], original_comments)
                expect_error(
                    "PATCH", "/v1/program/graphic-properties", 400, {}
                )

                data_list = _request(base, token, "GET", "/v1/program/data")
                self.assertIn("names", data_list)
                created_blob = _request(
                    base,
                    token,
                    "POST",
                    "/v1/program/data/probe_blob",
                    {"data": "aGVsbG8="},
                )
                self.assertFalse(created_blob["updated"])
                self.assertEqual(
                    _request(
                        base, token, "GET", "/v1/program/data/probe_blob"
                    )["data"],
                    "aGVsbG8=",
                )
                replaced_blob = _request(
                    base,
                    token,
                    "PUT",
                    "/v1/program/data/probe_blob",
                    {"data": "d29ybGQ="},
                )
                self.assertTrue(replaced_blob["updated"])
                expect_error(
                    "PUT", "/v1/program/data/bad_blob", 400, {"data": "!!!"}
                )
                expect_error("GET", "/v1/program/data/missing_blob", 404)
                deleted_blob = _request(
                    base, token, "DELETE", "/v1/program/data/probe_blob"
                )
                self.assertTrue(deleted_blob["deleted"])
                expect_error("DELETE", "/v1/program/data/probe_blob", 404)
                expect_error(
                    "PUT",
                    "/v1/program/data/EditOrder",
                    400,
                    {"data": "e30="},
                )

                general = _request(
                    base,
                    token,
                    "PUT",
                    "/v1/program/general-properties",
                    {"properties": {"probe.one": 1, "probe.two": "two"}},
                )
                self.assertEqual(general["properties"]["probe.one"], "1")
                self.assertEqual(
                    _request(
                        base,
                        token,
                        "GET",
                        "/v1/program/general-properties/probe.one",
                    )["value"],
                    "1",
                )
                revised = _request(
                    base,
                    token,
                    "POST",
                    "/v1/program/general-properties/probe.one",
                    {"value": "changed"},
                )
                self.assertEqual(revised["properties"]["probe.one"], "changed")
                patched = _request(
                    base,
                    token,
                    "PATCH",
                    "/v1/program/general-properties",
                    {"properties": {"probe.two": None}},
                )
                self.assertNotIn("probe.two", patched["properties"])
                deleted_general = _request(
                    base,
                    token,
                    "DELETE",
                    "/v1/program/general-properties/probe.one",
                )
                self.assertTrue(deleted_general["deleted"])
                expect_error(
                    "GET", "/v1/program/general-properties/probe.one", 404
                )

                translations = _request(
                    base,
                    token,
                    "POST",
                    "/v1/program/translations/fr",
                    {"translations": {"Hello": "Bonjour", "Line": "a\nb"}},
                )
                self.assertEqual(translations["translations"]["Line"], "a b")
                locale_list = _request(
                    base, token, "GET", "/v1/program/translations"
                )
                self.assertTrue(
                    any(
                        item["locale"].startswith("fr")
                        for item in locale_list["locales"]
                    )
                )
                self.assertEqual(
                    _request(
                        base, token, "GET", "/v1/program/translations/fr"
                    )["translations"]["Hello"],
                    "Bonjour",
                )
                expect_error(
                    "GET", "/v1/program/translations/en--US", 400
                )
                deleted_translation = _request(
                    base, token, "DELETE", "/v1/program/translations/fr"
                )
                self.assertTrue(deleted_translation["deleted"])
                expect_error(
                    "DELETE", "/v1/program/translations/fr", 404
                )

                _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks",
                    {"type": "parb", "x": 40, "y": 40, "referenceName": "p1"},
                )
                _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks",
                    {"type": "bbo", "x": 280, "y": 40, "referenceName": "b1"},
                )
                _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks",
                    {"type": "asvi", "x": 280, "y": 160, "referenceName": "s1"},
                )
                wire = _request(
                    base,
                    token,
                    "POST",
                    "/v1/wires",
                    {
                        "from": {"microblock": "p1", "receptacle": 0},
                        "to": {"microblock": "b1", "receptacle": 0},
                    },
                )
                wire_ref = wire["referenceName"]
                wire_points = _request(
                    base, token, "GET", f"/v1/wires/{wire_ref}"
                )["points"]
                start, end = wire_points[0], wire_points[-1]
                mid_y = start["y"] + 8
                routed_points = [
                    start,
                    {"x": start["x"], "y": mid_y},
                    {"x": end["x"], "y": mid_y},
                    end,
                ]
                patched_wire = _request(
                    base,
                    token,
                    "PATCH",
                    f"/v1/wires/{wire_ref}",
                    {"points": routed_points},
                )
                self.assertEqual(patched_wire["points"][0], start)
                self.assertEqual(patched_wire["points"][-1], end)
                expect_error(
                    "PATCH",
                    f"/v1/wires/{wire_ref}",
                    400,
                    {
                        "points": [
                            start,
                            {"x": start["x"] + 5, "y": start["y"] + 5},
                            end,
                        ]
                    },
                )
                expect_error(
                    "PATCH",
                    f"/v1/wires/{wire_ref}",
                    400,
                    {
                        "points": [
                            {"x": start["x"] + 8, "y": start["y"]},
                            end,
                        ]
                    },
                )

                fanout = _request(
                    base,
                    token,
                    "POST",
                    "/v1/properties/bulk",
                    {
                        "microblocks": ["p1", "b1"],
                        "properties": {"active text": "YES"},
                    },
                )
                self.assertEqual(fanout["summary"]["updated"], 2)
                expect_error(
                    "POST",
                    "/v1/properties/bulk",
                    409,
                    {
                        "updates": [
                            {
                                "microblock": "b1",
                                "property": "display name",
                                "value": "X",
                                "expectedValue": "WRONG",
                            }
                        ]
                    },
                )
                expect_error(
                    "POST",
                    "/v1/properties/bulk",
                    404,
                    {
                        "updates": [
                            {
                                "microblock": "p1",
                                "property": "active text",
                                "value": "A",
                            },
                            {
                                "microblock": "p1",
                                "property": "not-a-prop",
                                "value": "B",
                            },
                        ]
                    },
                )
                self.assertEqual(
                    _request(
                        base,
                        token,
                        "GET",
                        "/v1/microblocks/p1",
                    )["properties"]["active text"],
                    "YES",
                )
                non_atomic = _request(
                    base,
                    token,
                    "POST",
                    "/v1/properties/bulk",
                    {
                        "atomic": False,
                        "updates": [
                            {
                                "microblock": "p1",
                                "property": "active text",
                                "value": "ON2",
                            },
                            {
                                "microblock": "p1",
                                "property": "not-a-prop",
                                "value": "B",
                            },
                        ],
                    },
                )
                self.assertEqual(non_atomic["summary"]["updated"], 1)
                self.assertEqual(non_atomic["summary"]["failed"], 1)
                renamed = _request(
                    base,
                    token,
                    "POST",
                    "/v1/properties/bulk",
                    {
                        "updates": [
                            {
                                "microblock": "p1",
                                "property": "reference name",
                                "value": "p1_alt",
                            }
                        ]
                    },
                )
                self.assertEqual(renamed["summary"]["updated"], 1)
                _request(
                    base,
                    token,
                    "POST",
                    "/v1/properties/bulk",
                    {
                        "updates": [
                            {
                                "microblock": "p1_alt",
                                "property": "reference name",
                                "value": "p1",
                            }
                        ]
                    },
                )
                type_props = _request(
                    base, token, "GET", "/v1/microblock-types/bbo/properties"
                )
                self.assertGreater(type_props["count"], 0)
                self.assertFalse(type_props["custom"])
                mb_props = _request(
                    base, token, "GET", "/v1/microblocks/b1/properties"
                )
                self.assertGreater(mb_props["count"], 0)
                self.assertEqual(mb_props["microblock"]["referenceName"], "b1")
                custom_props = _request(
                    base, token, "GET", "/v1/microblock-types/custom/properties"
                )
                self.assertGreater(custom_props["count"], 0)
                self.assertTrue(custom_props["custom"])

                rect = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures",
                    {
                        "type": "rectangle",
                        "x": 80,
                        "y": 120,
                        "width": 40,
                        "height": 30,
                        "fillPattern": "solid",
                        "linePattern": "2",
                        "foreground": "#ff8800",
                    },
                )
                rect_ref = rect["referenceName"]
                self.assertEqual(
                    _request(
                        base, token, "GET", f"/v1/figures/{rect_ref}"
                    )["fillPattern"],
                    "solid",
                )
                rect_updated = _request(
                    base,
                    token,
                    "PATCH",
                    f"/v1/figures/{rect_ref}",
                    {
                        "width": 60,
                        "height": 50,
                        "fillPattern": None,
                        "foreground": [1, 2, 3],
                    },
                )
                self.assertEqual(rect_updated["bounds"]["width"], 60)
                self.assertEqual(rect_updated["bounds"]["height"], 50)
                self.assertIsNone(rect_updated["fillPattern"])
                self.assertEqual(rect_updated["foreground"], "#010203")
                undo_before_noop = _request(
                    base, token, "GET", "/v1/status"
                )["undoSize"]
                _request(
                    base,
                    token,
                    "PATCH",
                    f"/v1/figures/{rect_ref}",
                    {"width": 60, "height": 50},
                )
                self.assertEqual(
                    _request(base, token, "GET", "/v1/status")["undoSize"],
                    undo_before_noop,
                )
                self.assertTrue(
                    _request(
                        base, token, "DELETE", f"/v1/figures/{rect_ref}"
                    )["deleted"]
                )
                expect_error("GET", f"/v1/figures/{rect_ref}", 404)

                ellipse = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures",
                    {
                        "type": "ellipse",
                        "x": 140,
                        "y": 120,
                        "width": 50,
                        "height": 20,
                    },
                )
                ellipse_updated = _request(
                    base,
                    token,
                    "PATCH",
                    f"/v1/figures/{ellipse['referenceName']}",
                    {"width": 55, "height": 25},
                )
                self.assertEqual(ellipse_updated["bounds"]["width"], 55)
                self.assertTrue(
                    _request(
                        base,
                        token,
                        "DELETE",
                        f"/v1/figures/{ellipse['referenceName']}",
                    )["deleted"]
                )

                arc = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures",
                    {
                        "type": "arc",
                        "x": 200,
                        "y": 120,
                        "radius": 30,
                        "startAngle": 0,
                        "endAngle": 90,
                    },
                )
                arc_updated = _request(
                    base,
                    token,
                    "PATCH",
                    f"/v1/figures/{arc['referenceName']}",
                    {"radius": 40, "startAngle": 10, "endAngle": 120},
                )
                self.assertEqual(arc_updated["radius"], 40)
                self.assertTrue(
                    _request(
                        base,
                        token,
                        "DELETE",
                        f"/v1/figures/{arc['referenceName']}",
                    )["deleted"]
                )

                line = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures",
                    {
                        "type": "line",
                        "x": 260,
                        "y": 120,
                        "points": [
                            {"x": 260, "y": 120},
                            {"x": 300, "y": 120},
                            {"x": 300, "y": 150},
                        ],
                    },
                )
                line_updated = _request(
                    base,
                    token,
                    "PATCH",
                    f"/v1/figures/{line['referenceName']}",
                    {
                        "points": [
                            {"x": 260, "y": 120},
                            {"x": 260, "y": 150},
                            {"x": 300, "y": 150},
                        ]
                    },
                )
                self.assertEqual(len(line_updated["points"]), 3)
                _request(
                    base,
                    token,
                    "DELETE",
                    f"/v1/figures/{line['referenceName']}",
                )
                expect_error(
                    "POST",
                    "/v1/figures",
                    400,
                    {
                        "type": "line",
                        "points": [
                            {"x": 260, "y": 120},
                            {"x": 261, "y": 120},
                        ],
                    },
                )

                polygon = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures",
                    {
                        "type": "polygon",
                        "x": 320,
                        "y": 120,
                        "points": [
                            {"x": 320, "y": 120},
                            {"x": 350, "y": 120},
                            {"x": 340, "y": 145},
                        ],
                    },
                )
                polygon_updated = _request(
                    base,
                    token,
                    "PATCH",
                    f"/v1/figures/{polygon['referenceName']}",
                    {
                        "points": [
                            {"x": 320, "y": 120},
                            {"x": 360, "y": 120},
                            {"x": 360, "y": 150},
                            {"x": 320, "y": 150},
                        ]
                    },
                )
                self.assertEqual(len(polygon_updated["points"]), 4)
                _request(
                    base,
                    token,
                    "DELETE",
                    f"/v1/figures/{polygon['referenceName']}",
                )

                point = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures",
                    {
                        "type": "point",
                        "x": 380,
                        "y": 120,
                        "foreground": "#00ff00",
                    },
                )
                point_updated = _request(
                    base,
                    token,
                    "PATCH",
                    f"/v1/figures/{point['referenceName']}",
                    {"x": 388, "y": 128, "foreground": "#0000ff"},
                )
                self.assertEqual(point_updated["foreground"], "#0000ff")
                self.assertNotEqual(point_updated["coordinates"], point["coordinates"])
                _request(
                    base,
                    token,
                    "DELETE",
                    f"/v1/figures/{point['referenceName']}",
                )

                image = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures",
                    {
                        "type": "image",
                        "x": 420,
                        "y": 120,
                        "data": _tiny_png_b64(),
                        "width": 20,
                        "height": 15,
                    },
                )
                image_updated = _request(
                    base,
                    token,
                    "PATCH",
                    f"/v1/figures/{image['referenceName']}",
                    {"width": 30, "height": 25},
                )
                self.assertEqual(image_updated["width"], 30)
                self.assertEqual(image_updated["height"], 25)
                _request(
                    base,
                    token,
                    "DELETE",
                    f"/v1/figures/{image['referenceName']}",
                )
                expect_error(
                    "POST", "/v1/figures", 400, {"type": "image", "data": "!!!"}
                )

                text = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures",
                    {
                        "type": "text",
                        "x": 460,
                        "y": 120,
                        "text": "hello",
                        "bold": True,
                        "size": 8,
                        "transparentBackground": True,
                        "direction": "vertical",
                        "glyphSet": "wafer",
                    },
                )
                self.assertTrue(text["bold"])
                self.assertTrue(text["transparentBackground"])
                self.assertEqual(text["direction"], "vertical")
                self.assertEqual(text["glyphSet"], "wafer")
                text_updated = _request(
                    base,
                    token,
                    "PATCH",
                    f"/v1/figures/{text['referenceName']}",
                    {
                        "text": "world",
                        "italic": True,
                        "direction": "normal",
                        "transparentBackground": False,
                    },
                )
                self.assertEqual(text_updated["text"], "world")
                self.assertTrue(text_updated["italic"])
                self.assertEqual(text_updated["direction"], "normal")
                self.assertFalse(text_updated["transparentBackground"])
                expect_error(
                    "PATCH",
                    f"/v1/figures/{text['referenceName']}",
                    400,
                    {"glyphSet": "bad-glyph"},
                )
                _request(
                    base,
                    token,
                    "DELETE",
                    f"/v1/figures/{text['referenceName']}",
                )
                expect_error(
                    "POST",
                    "/v1/figures",
                    400,
                    {"type": "rectangle", "foreground": "#12345678"},
                )
                expect_error(
                    "POST",
                    "/v1/figures",
                    400,
                    {"type": "rectangle", "bogus": 1},
                )

                label = _request(
                    base,
                    token,
                    "POST",
                    "/v1/labels",
                    {"name": "PROBE", "x": 40, "y": 200},
                )
                label_ref = label["referenceName"]
                label_updated = _request(
                    base,
                    token,
                    "PATCH",
                    f"/v1/labels/{label_ref}",
                    {"name": "PROBE2", "input": False, "x": 48, "y": 208},
                )
                self.assertEqual(label_updated["name"], "PROBE2")
                self.assertFalse(label_updated["input"])
                self.assertEqual(
                    _request(base, token, "GET", "/v1/labels/PROBE2")[
                        "referenceName"
                    ],
                    label_ref,
                )
                regex_find = _request(
                    base,
                    token,
                    "POST",
                    "/v1/find",
                    {
                        "query": "^probe2$",
                        "regex": True,
                        "wholeText": True,
                        "includeMicroblocks": False,
                        "includeTextFigures": False,
                    },
                )
                self.assertTrue(
                    any(item["kind"] == "label" for item in regex_find["matches"])
                )
                case_find = _request(
                    base,
                    token,
                    "POST",
                    "/v1/find",
                    {"query": "probe2", "caseSensitive": True},
                )
                self.assertEqual(case_find["count"], 0)
                truncated_find = _request(
                    base,
                    token,
                    "POST",
                    "/v1/find",
                    {"query": ".", "regex": True, "limit": 1},
                )
                self.assertEqual(truncated_find["count"], 1)
                self.assertTrue(truncated_find["truncated"])
                expect_error(
                    "POST",
                    "/v1/replace",
                    400,
                    {"query": "(", "replacement": "x", "regex": True},
                )
                expect_error(
                    "POST",
                    "/v1/replace",
                    400,
                    {
                        "query": "(PROBE2)",
                        "replacement": "$2",
                        "regex": True,
                    },
                )
                replaced_label = _request(
                    base,
                    token,
                    "POST",
                    "/v1/replace",
                    {
                        "query": "PROBE2",
                        "replacement": "RENAMED",
                        "apply": True,
                        "includeMicroblocks": False,
                        "includeTextFigures": False,
                    },
                )
                self.assertTrue(replaced_label["applied"])
                self.assertGreaterEqual(replaced_label["changed"], 1)
                self.assertEqual(
                    _request(base, token, "GET", "/v1/labels/RENAMED")[
                        "referenceName"
                    ],
                    label_ref,
                )
                self.assertTrue(
                    _request(
                        base, token, "DELETE", f"/v1/labels/{label_ref}"
                    )["deleted"]
                )
                expect_error("GET", f"/v1/labels/{label_ref}", 404)

                rnet = _request(
                    base, token, "GET", "/v1/program/rnet-menu-order"
                )
                self.assertGreaterEqual(rnet["count"], 1)
                show_first = rnet["showFirstValueFor10Seconds"]
                toggled = _request(
                    base,
                    token,
                    "PUT",
                    "/v1/program/rnet-menu-order",
                    {"showFirstValueFor10Seconds": not show_first},
                )
                self.assertEqual(
                    toggled["showFirstValueFor10Seconds"], not show_first
                )
                _request(
                    base,
                    token,
                    "PUT",
                    "/v1/program/rnet-menu-order",
                    {"showFirstValueFor10Seconds": show_first},
                )
                rnet_order = [entry["referenceName"] for entry in rnet["entries"]]
                reordered = _request(
                    base,
                    token,
                    "PUT",
                    "/v1/program/rnet-menu-order",
                    {"order": list(reversed(rnet_order))},
                )
                self.assertEqual(reordered["count"], len(rnet_order))
                rnet_entry = next(
                    entry for entry in rnet["entries"] if entry["referenceName"] == "s1"
                )
                if rnet_entry["screenOptions"]:
                    option = rnet_entry["screenOptions"][0]
                    option_body = {
                        "microblock": "s1",
                        "screen": option["screen"],
                        "selected": not option["selected"],
                    }
                    if option.get("displayNameKey") is not None:
                        option_body["displayNameKey"] = option["displayNameKey"]
                    changed_rnet = _request(
                        base,
                        token,
                        "PUT",
                        "/v1/program/rnet-menu-order",
                        {"screenOptions": [option_body]},
                    )
                    changed_entry = next(
                        entry
                        for entry in changed_rnet["entries"]
                        if entry["referenceName"] == "s1"
                    )
                    changed_option = next(
                        candidate
                        for candidate in changed_entry["screenOptions"]
                        if candidate["screen"] == option["screen"]
                        and candidate.get("displayNameKey")
                        == option.get("displayNameKey")
                    )
                    self.assertEqual(
                        changed_option["selected"], not option["selected"]
                    )
                    restore_body = dict(option_body)
                    restore_body["selected"] = option["selected"]
                    _request(
                        base,
                        token,
                        "PUT",
                        "/v1/program/rnet-menu-order",
                        {"screenOptions": [restore_body]},
                    )
                expect_error(
                    "PUT",
                    "/v1/program/rnet-menu-order",
                    400,
                    {"bogus": 1},
                )
                expect_error(
                    "PUT", "/v1/program/rnet-menu-order", 400, {}
                )

                regular = _request(
                    base,
                    token,
                    "POST",
                    "/v1/groups",
                    {
                        "type": "regular",
                        "items": [
                            {"kind": "microblock", "id": "p1"},
                            {"kind": "microblock", "id": "b1"},
                        ],
                    },
                )
                self.assertGreaterEqual(regular["count"], 1)
                regular_group = next(
                    group
                    for group in regular["groups"]
                    if group["type"] == "regular"
                )
                self.assertTrue(
                    {"p1", "b1"}
                    <= {
                        item["referenceName"]
                        for item in regular_group["microblocks"]
                    }
                )
                ungrouped = _request(
                    base,
                    token,
                    "POST",
                    "/v1/groups/ungroup",
                    {
                        "type": "regular",
                        "items": [{"kind": "microblock", "id": "p1"}],
                    },
                )
                self.assertEqual(ungrouped["count"], 0)
                if certified_supported:
                    certified = _request(
                        base,
                        token,
                        "POST",
                        "/v1/groups",
                        {
                            "type": "certified",
                            "items": [{"kind": "microblock", "id": "p1"}],
                            "regulations": {
                                "name": "Probe",
                                "type": "Title24",
                            },
                        },
                    )
                    self.assertEqual(certified["count"], 1)
                    certified_group = certified["groups"][0]
                    self.assertEqual(certified_group["type"], "certified")
                    self.assertEqual(certified_group["regulations"]["name"], "Probe")
                    certified_updated = _request(
                        base,
                        token,
                        "PATCH",
                        "/v1/groups/certified",
                        {
                            "items": [{"kind": "microblock", "id": "p1"}],
                            "regulations": {
                                "name": "Probe2",
                                "description": "updated",
                            },
                        },
                    )
                    self.assertEqual(
                        certified_updated["groups"][0]["regulations"]["name"],
                        "Probe2",
                    )
                else:
                    for method, path, body in [
                        (
                            "POST",
                            "/v1/groups",
                            {
                                "type": "certified",
                                "items": [{"kind": "microblock", "id": "p1"}],
                                "regulations": {"name": "Probe", "type": "Title24"},
                            },
                        ),
                        (
                            "PATCH",
                            "/v1/groups/certified",
                            {
                                "items": [{"kind": "microblock", "id": "p1"}],
                                "regulations": {"name": "Probe2"},
                            },
                        ),
                        (
                            "POST",
                            "/v1/groups/ungroup",
                            {
                                "type": "certified",
                                "items": [{"kind": "microblock", "id": "p1"}],
                            },
                        ),
                    ]:
                        with self.assertRaises(urllib.error.HTTPError) as caught:
                            _request(base, token, method, path, body)
                        self.assertEqual(caught.exception.code, 501)
                        error = json.loads(caught.exception.read().decode("utf-8"))
                        self.assertEqual(
                            error["error"]["code"], "certified_groups_unsupported"
                        )
                ungrouped_all = _request(
                    base,
                    token,
                    "POST",
                    "/v1/groups/ungroup",
                    {
                        "type": "all",
                        "items": [{"kind": "microblock", "id": "p1"}],
                    },
                )
                self.assertEqual(ungrouped_all["count"], 0)
                expect_error("POST", "/v1/groups", 409, {"items": []})
                expect_error(
                    "POST",
                    "/v1/groups",
                    400,
                    {
                        "type": "bad",
                        "items": [{"kind": "microblock", "id": "p1"}],
                    },
                )

                fig1 = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures",
                    {
                        "type": "rectangle",
                        "x": 500,
                        "y": 200,
                        "width": 20,
                        "height": 20,
                    },
                )
                fig2 = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures",
                    {
                        "type": "rectangle",
                        "x": 540,
                        "y": 200,
                        "width": 20,
                        "height": 20,
                    },
                )
                initial_order = _request(
                    base, token, "GET", "/v1/figures/order"
                )["order"]
                self.assertEqual(
                    initial_order,
                    [fig1["referenceName"], fig2["referenceName"]],
                )
                reverse_order = _request(
                    base,
                    token,
                    "PUT",
                    "/v1/figures/order",
                    {"order": list(reversed(initial_order))},
                )
                self.assertEqual(
                    reverse_order["order"], list(reversed(initial_order))
                )
                # Paint order is back-to-front, so "front" moves the figure
                # to the end of the list.
                front_order = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures/order",
                    {"figure": initial_order[1], "action": "front"},
                )
                self.assertEqual(
                    front_order["order"], [initial_order[0], initial_order[1]]
                )
                backward_order = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures/order",
                    {"figure": initial_order[1], "action": "backward"},
                )
                self.assertEqual(
                    backward_order["order"], [initial_order[1], initial_order[0]]
                )
                forward_order = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures/order",
                    {"figure": initial_order[1], "action": "forward"},
                )
                self.assertEqual(
                    forward_order["order"], [initial_order[0], initial_order[1]]
                )
                back_order = _request(
                    base,
                    token,
                    "POST",
                    "/v1/figures/order",
                    {"figure": initial_order[1], "action": "back"},
                )
                self.assertEqual(
                    back_order["order"], [initial_order[1], initial_order[0]]
                )
                expect_error(
                    "POST",
                    "/v1/figures/order",
                    400,
                    {"figure": initial_order[0], "action": "sideways"},
                )

                expect_error(
                    "GET",
                    "/v1/program/protocol-mapping"
                    "?protocol=n2&option=program%20id",
                    400,
                )
                expect_error(
                    "GET",
                    "/v1/program/protocol-mapping"
                    "?protocol=lon&option=bad",
                    400,
                )
                expect_error(
                    "GET",
                    "/v1/program/protocol-mapping"
                    "?protocol=lon&option=program%20id",
                    404,
                )
                expect_error(
                    "GET",
                    "/v1/microblocks/b1/protocol-mapping?protocol=bad",
                    400,
                )
                expect_error(
                    "GET",
                    "/v1/microblocks/b1/protocol-mapping?protocol=n2",
                    404,
                )
                expect_error(
                    "GET",
                    "/v1/microblocks/b1/protocol-mapping?protocol=modbus",
                    404,
                )
                expect_error(
                    "GET",
                    "/v1/microblocks/b1/protocol-mapping?protocol=lon",
                    404,
                )
                expect_error(
                    "GET",
                    "/v1/microblocks/s1/protocol-mapping?protocol=lon",
                    404,
                )

                selected = _request(
                    base,
                    token,
                    "POST",
                    "/v1/selection",
                    {"items": [{"kind": "microblock", "id": "p1"}]},
                )
                self.assertEqual(
                    selected["selection"]["counts"]["microblocks"], 1
                )
                selection = _request(
                    base, token, "GET", "/v1/selection?scope=root"
                )
                self.assertEqual(selection["selection"]["counts"]["total"], 1)
                cleared = _request(
                    base, token, "POST", "/v1/selection", {"clear": True}
                )
                self.assertTrue(cleared["selection"]["empty"])
                expect_error(
                    "POST", "/v1/selection", 400, {"items": "bad"}
                )
                expect_error(
                    "POST",
                    "/v1/selection",
                    400,
                    {
                        "clear": True,
                        "items": [{"kind": "microblock", "id": "p1"}],
                    },
                )

                errors = _request(base, token, "GET", "/v1/errors")
                self.assertTrue(errors["synchronous"])
                self.assertIn("errors", errors)
                validate_fatal = _request(
                    base, token, "POST", "/v1/validate", {"fatalOnly": True}
                )
                self.assertTrue(validate_fatal["fatalOnly"])
                self.assertTrue(validate_fatal["synchronous"])
                validate_get = _request(
                    base, token, "GET", "/v1/validate?fatalOnly=true"
                )
                self.assertTrue(validate_get["fatalOnly"])
                program_summary = _request(
                    base, token, "GET", "/v1/program?summary=true"
                )
                self.assertIn("logic", program_summary)
                self.assertIn("errorCount", program_summary)
                self.assertEqual(program_summary["errorCount"], errors["count"])
                program_page = _request(
                    base,
                    token,
                    "GET",
                    "/v1/program?includeProperties=false&limit=1",
                )
                self.assertEqual(program_page["logic"]["pagination"]["limit"], 1)
                self.assertEqual(
                    len(program_page["logic"]["microblocks"]), 1
                )
                self.assertTrue(program_page["logic"]["pagination"]["hasMore"])
                markdown_type, markdown_bytes = _request_raw(
                    base, token, "GET", "/v1/program/netlist?format=markdown"
                )
                self.assertTrue(markdown_type.startswith("text/markdown"))
                self.assertGreater(len(markdown_bytes), 20)
                ssa_type, ssa_bytes = _request_raw(
                    base, token, "GET", "/v1/program/netlist?format=ssa"
                )
                self.assertTrue(ssa_type.startswith("text/plain"))
                self.assertGreater(len(ssa_bytes), 20)
                if target_class == "uni":
                    self.assertGreaterEqual(errors["count"], 1)
                image_content_type, image_bytes = _request_raw(
                    base,
                    token,
                    "GET",
                    "/v1/image?crop=true&transparent=true&maxWidth=300",
                )
                self.assertTrue(image_content_type.startswith("image/png"))
                self.assertGreater(len(image_bytes), 100)

                custom = _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks",
                    {
                        "type": "custom",
                        "x": 600,
                        "y": 200,
                        "referenceName": "cust_outer",
                    },
                )
                self.assertTrue(custom["custom"])
                custom_type_props = _request(
                    base, token, "GET", "/v1/microblock-types/custom/properties"
                )
                self.assertTrue(custom_type_props["custom"])
                self.assertGreater(custom_type_props["count"], 0)
                nested_types = _request(
                    base, token, "GET", "/v1/types?scope=root/cust_outer"
                )
                self.assertIn(
                    "and", {item["id"] for item in nested_types["types"]}
                )
                self.assertEqual(
                    _request(
                        base, token, "GET", "/v1/groups?scope=root/cust_outer"
                    )["scope"],
                    "root/cust_outer",
                )
                _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks?scope=root/cust_outer",
                    {"type": "and", "x": 20, "y": 20, "referenceName": "inner_a"},
                )
                _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks?scope=root/cust_outer",
                    {"type": "or", "x": 100, "y": 20, "referenceName": "inner_b"},
                )
                self.assertEqual(
                    _request(
                        base, token, "GET", "/v1/microblocks/cust_outer/logic"
                    )["counts"]["microblocks"],
                    2,
                )
                inner_find = _request(
                    base,
                    token,
                    "POST",
                    "/v1/find?scope=root/cust_outer",
                    {"query": "inner_"},
                )
                self.assertGreaterEqual(inner_find["count"], 2)
                inner_order = _request(
                    base,
                    token,
                    "GET",
                    "/v1/program/edit-order?scope=root/cust_outer",
                )
                self.assertEqual(inner_order["count"], 2)
                inner_changed = _request(
                    base,
                    token,
                    "PUT",
                    "/v1/program/edit-order?scope=root/cust_outer",
                    {"order": ["inner_b", "inner_a"]},
                )
                self.assertEqual(
                    inner_changed["referenceNames"], ["inner_b", "inner_a"]
                )
                inner_moved = _request(
                    base,
                    token,
                    "POST",
                    "/v1/program/edit-order/move?scope=root/cust_outer",
                    {"microblock": "inner_a", "direction": "top"},
                )
                self.assertEqual(
                    inner_moved["referenceNames"], ["inner_a", "inner_b"]
                )
                inner_replace = _request(
                    base,
                    token,
                    "POST",
                    "/v1/replace?scope=root/cust_outer",
                    {
                        "query": "inner_a",
                        "replacement": "inner_c",
                        "apply": True,
                    },
                )
                self.assertTrue(inner_replace["applied"])
                self.assertGreaterEqual(inner_replace["changed"], 1)
                inner_after = _request(
                    base, token, "GET", "/v1/microblocks/cust_outer/logic"
                )
                self.assertIn(
                    "inner_c",
                    [
                        item["referenceName"]
                        for item in inner_after["microblocks"]
                    ],
                )
                inner_netlist = _request(
                    base,
                    token,
                    "GET",
                    "/v1/program/netlist?scope=root/cust_outer",
                )
                self.assertEqual(inner_netlist["scope"], "root/cust_outer")
                duplicated_inner = _request(
                    base,
                    token,
                    "POST",
                    "/v1/logic/duplicate?scope=root/cust_outer",
                    {"items": [{"kind": "microblock", "id": "inner_c"}]},
                )
                self.assertTrue(duplicated_inner["duplicated"])
                _request(
                    base,
                    token,
                    "POST",
                    "/v1/logic/delete?scope=root/cust_outer",
                    {
                        "items": [
                            {
                                "kind": "microblock",
                                "id": duplicated_inner["microblocks"][0]["id"],
                            }
                        ]
                    },
                )

                _request(
                    base,
                    token,
                    "POST",
                    "/v1/selection",
                    {"items": [{"kind": "microblock", "id": "p1"}]},
                )
                selected_export_path = home / "selected_export"
                selected_export = _request(
                    base,
                    token,
                    "POST",
                    "/v1/symbols/export",
                    {
                        "path": str(selected_export_path),
                        "selectedOnly": True,
                    },
                )
                self.assertTrue(selected_export["selectedOnly"])
                self.assertTrue(selected_export["path"].endswith(".logicsymbol"))
                self.assertTrue(Path(selected_export["path"]).is_file())
                self.assertGreaterEqual(
                    selected_export["counts"]["microblocks"], 1
                )
                _request(base, token, "POST", "/v1/selection", {"clear": True})
                expect_error(
                    "POST",
                    "/v1/symbols/export",
                    409,
                    {"path": str(selected_export_path)},
                )
                overwritten_export = _request(
                    base,
                    token,
                    "POST",
                    "/v1/symbols/export",
                    {
                        "path": str(selected_export_path),
                        "overwrite": True,
                    },
                )
                self.assertTrue(overwritten_export["exported"])
                inner_export_path = home / "inner_export.logicsymbol"
                _request(
                    base,
                    token,
                    "POST",
                    "/v1/symbols/export?scope=root/cust_outer",
                    {"path": str(inner_export_path)},
                )
                _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks",
                    {
                        "type": "custom",
                        "x": 700,
                        "y": 200,
                        "referenceName": "cust_import",
                    },
                )
                imported = _request(
                    base,
                    token,
                    "POST",
                    "/v1/symbols?scope=root/cust_import",
                    {"path": str(inner_export_path)},
                )
                self.assertTrue(imported["imported"])
                self.assertGreaterEqual(len(imported["microblocks"]), 2)

                probe_file = home / "probe_saved.equipment"
                saved = _request(
                    base,
                    token,
                    "POST",
                    "/v1/save",
                    {"path": str(probe_file)},
                )
                self.assertTrue(saved["saved"])
                expect_error(
                    "POST",
                    "/v1/program/new",
                    400,
                    {
                        "equipmentClassification": "not-a-real-class",
                        "discardCurrent": True,
                    },
                )
                recovered = _request(base, token, "GET", "/v1/status")
                self.assertTrue(recovered["activeControlProgram"])
                self.assertEqual(
                    Path(recovered["file"]).resolve(), probe_file.resolve()
                )
                fresh = _request(
                    base,
                    token,
                    "POST",
                    "/v1/program/new",
                    {
                        "description": "fresh",
                        "metric": True,
                        "discardCurrent": True,
                    },
                )
                self.assertTrue(fresh["created"])
                self.assertTrue(fresh["settings"]["metric"])
                self.assertEqual(fresh["settings"]["description"], "fresh")
                fresh_status = _request(base, token, "GET", "/v1/status")
                self.assertTrue(fresh_status["activeControlProgram"])
                self.assertIsNone(fresh_status["file"])
                closed_fresh = _request(
                    base,
                    token,
                    "POST",
                    "/v1/program/close",
                    {"discard": True},
                )
                self.assertTrue(closed_fresh["closed"])
                reopened = _request(
                    base,
                    token,
                    "POST",
                    "/v1/program/open",
                    {"path": str(probe_file)},
                )
                self.assertTrue(reopened["opened"])
                self.assertEqual(
                    Path(
                        _request(base, token, "GET", "/v1/status")["file"]
                    ).resolve(),
                    probe_file.resolve(),
                )
            finally:
                _stop_eikon(process, home, base, token)

    def test_simulation_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            process = None
            base = None
            token = None
            try:
                process, base, token = _start_eikon(
                    home, os.environ["EIKON_EXE"]
                )
                created = _request(
                    base,
                    token,
                    "POST",
                    "/v1/microblocks",
                    {
                        "type": "parb",
                        "x": 40,
                        "y": 40,
                        "properties": {"reference name": "sim_parb"},
                    },
                )
                self.assertEqual(created["referenceName"], "sim_parb")
                initial = _request(base, token, "GET", "/v1/simulation")
                self.assertFalse(initial["initialized"])
                started = _request(
                    base,
                    token,
                    "POST",
                    "/v1/simulation/start",
                    {
                        "stepEveryMs": 100,
                        "oneStepMs": 60000,
                        "communicationsOk": True,
                        "autoStart": False,
                    },
                )
                self.assertTrue(started["initialized"])
                self.assertFalse(started["running"])
                before_time = started["simulatedTimeMillis"]
                updated = _request(
                    base,
                    token,
                    "POST",
                    "/v1/simulation/values",
                    {
                        "values": [
                            {
                                "microblock": "sim_parb",
                                "property": "default value",
                                "value": True,
                            }
                        ]
                    },
                )
                self.assertEqual(updated["applied"][0]["microblock"], "sim_parb")
                self.assertEqual(updated["applied"][0]["value"], "true")
                stepped = _request(
                    base, token, "POST", "/v1/simulation/step", {}
                )
                self.assertTrue(stepped["initialized"])
                self.assertFalse(stepped["running"])
                self.assertGreater(stepped["simulatedTimeMillis"], before_time)
                self.assertTrue(
                    any(
                        item.get("microblock") == "sim_parb"
                        for item in stepped.get("outputs", [])
                    )
                )
                settings = _request(
                    base,
                    token,
                    "POST",
                    "/v1/simulation/settings",
                    {"stepEveryMs": 200, "oneStepMs": 120000},
                )
                self.assertEqual(settings["stepEveryMs"], 200)
                self.assertEqual(settings["oneStepMs"], 120000)
                running = _request(
                    base, token, "POST", "/v1/simulation/run", {}
                )
                self.assertTrue(running["running"])
                stopped = _request(
                    base, token, "POST", "/v1/simulation/stop", {}
                )
                self.assertFalse(stopped["running"])
                ended = _request(
                    base, token, "POST", "/v1/simulation/end", {}
                )
                self.assertTrue(ended["ended"])
                final = _request(base, token, "GET", "/v1/simulation")
                self.assertFalse(final["initialized"])
            finally:
                _stop_eikon(process, home, base, token)


if __name__ == "__main__":
    unittest.main()
