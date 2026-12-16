from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "eikon-rest-server.logic-script"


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
            finally:
                if data is not None and base is not None and token is not None:
                    try:
                        _request(base, token, "POST", "/v1/shutdown")
                    except Exception:
                        pass
                try:
                    process.wait(timeout=30)
                except Exception:
                    process.kill()


if __name__ == "__main__":
    unittest.main()
