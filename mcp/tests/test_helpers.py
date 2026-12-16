from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import eikon_mcp.server as server
from eikon_mcp.client import EikonApiError, EikonClient, encode_scope, quote_id
from eikon_mcp.server import FigureSpec, FigureUpdate, _markdown_lookup


class MarkdownReferenceTests(unittest.TestCase):
    def test_parent_section_includes_subsections(self) -> None:
        markdown = server._API_INTERNALS_RESOURCE.read_text(encoding="utf-8")
        for query in ("DTO", "addressing", "simulation"):
            result = _markdown_lookup(
                markdown,
                query=query,
                full=False,
                source="test",
                note="test",
            )
            self.assertGreater(len(result["markdown"]), 1000, query)


class ReferencePagingTests(unittest.TestCase):
    def test_partial_match_reports_total_and_truncation(self) -> None:
        result = server.eikon_get_microblock_reference(query="value", limit=5)
        self.assertEqual(result["count"], 5)
        self.assertGreater(result["total"], 5)
        self.assertTrue(result["truncated"])
        self.assertEqual(result["offset"], 0)
        self.assertEqual(len(result["items"]), 5)
        self.assertIn("typeId", result["items"][0])

    def test_exact_match_exposes_type_aliases(self) -> None:
        result = server.eikon_get_microblock_reference(query="bbi")
        self.assertEqual(result["typeId"], "bbi")
        self.assertEqual(result["displayName"], "BACnet Binary Input")

    def test_ambiguous_display_name_prefers_exact_type_id(self) -> None:
        result = server.eikon_get_microblock_reference(query="AND")
        self.assertEqual(result["typeId"], "and")


class FigureSpecTests(unittest.TestCase):
    def test_snake_case_aliases_are_preserved(self) -> None:
        figure = FigureSpec(
            type="arc",
            x=1,
            y=2,
            radius=3,
            start_angle=45,
            end_angle=180,
        )
        dumped = figure.model_dump(by_alias=True, exclude_none=True)
        self.assertEqual(dumped["startAngle"], 45)
        self.assertEqual(dumped["endAngle"], 180)

    def test_unknown_fields_are_rejected(self) -> None:
        with self.assertRaises(Exception):
            FigureSpec(type="arc", unknown_field=1)
        with self.assertRaises(Exception):
            FigureUpdate(unknown_field=1)

    def test_rgb_color_arrays_are_preserved(self) -> None:
        figure = FigureSpec(type="text", foreground=[1, 2, 3], background="#aabbcc")
        dumped = figure.model_dump(by_alias=True, exclude_none=True)
        self.assertEqual(dumped["foreground"], [1, 2, 3])
        self.assertEqual(dumped["background"], "#aabbcc")


class ClientDiscoveryTests(unittest.TestCase):
    def test_handshake_host_is_used_and_ipv6_is_bracketed(self) -> None:
        for host, expected in (
            ("127.0.0.1", "http://127.0.0.1:4321"),
            ("::1", "http://[::1]:4321"),
            ("0.0.0.0", "http://127.0.0.1:4321"),
        ):
            with tempfile.TemporaryDirectory() as directory, patch.dict(
                os.environ, {}, clear=True
            ):
                path = Path(directory) / "handshake.json"
                path.write_text(
                    json.dumps({"port": 4321, "token": "token", "host": host}),
                    encoding="utf-8",
                )
                client = EikonClient(handshake_path=path)
                try:
                    self.assertEqual(client._discover()[0], expected)
                finally:
                    client.close()

    def test_invalid_handshake_fields_raise_api_error(self) -> None:
        payloads = [
            [],
            {"port": "not-a-port", "token": "token"},
            {"port": 4321.5, "token": "token"},
            {"port": 70000, "token": "token"},
            {"port": 4321, "token": 123},
            {"port": 4321},
        ]
        for payload in payloads:
            with tempfile.TemporaryDirectory() as directory, patch.dict(
                os.environ, {}, clear=True
            ):
                path = Path(directory) / "handshake.json"
                path.write_text(json.dumps(payload), encoding="utf-8")
                client = EikonClient(handshake_path=path)
                try:
                    with self.assertRaises(EikonApiError):
                        client._discover()
                finally:
                    client.close()

    def test_quote_id_encodes_path_separators(self) -> None:
        self.assertEqual(quote_id("a/b+c%41"), "a%2Fb%2Bc%2541")

    def test_encode_scope_accepts_only_root_and_active(self) -> None:
        self.assertEqual(encode_scope(None), "root")
        self.assertEqual(encode_scope(" ROOT "), "root")
        self.assertEqual(encode_scope("ACTIVE"), "active")
        with self.assertRaises(ValueError):
            encode_scope("all")

    def test_eikon_api_home_is_used_for_handshake(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("EIKON_HANDSHAKE", None)
            os.environ["EIKON_API_HOME"] = r"C:\tmp\eikon-home"
            from eikon_mcp.client import default_handshake_path

            self.assertEqual(
                default_handshake_path(),
                Path(r"C:\tmp\eikon-home") / "handshake.json",
            )

    def test_fallback_handshake_path_matches_server(self) -> None:
        from eikon_mcp.client import default_handshake_path

        with patch.dict(os.environ, {}, clear=True), patch(
            "pathlib.Path.home", return_value=Path(r"C:\Users\tester")
        ):
            self.assertEqual(
                default_handshake_path(),
                Path(r"C:\Users\tester") / "EikonRestApi" / "handshake.json",
            )


class BundledDocsTests(unittest.TestCase):
    def test_docs_match_bundled_copies(self) -> None:
        docs = Path(__file__).resolve().parents[2] / "docs"
        if not docs.is_dir():
            self.skipTest("docs directory not present")
        resources = {
            "api-internals.md": server._API_INTERNALS_RESOURCE,
            "microblock-reference.md": server._REFERENCE_MARKDOWN_RESOURCE,
            "ocl-reference.md": server._OCL_MARKDOWN_RESOURCE,
        }
        for name, resource in resources.items():
            with self.subTest(document=name):
                self.assertEqual(
                    resource.read_text(encoding="utf-8"),
                    (docs / name).read_text(encoding="utf-8"),
                    f"{name} is out of sync with docs/{name}",
                )


class ErrorTests(unittest.TestCase):
    def test_structured_error_details_are_preserved(self) -> None:
        error = EikonApiError(
            "failed",
            status=409,
            code="placement_collision",
            details={"x": 1},
        )
        message = str(server._tool_error(error))
        self.assertIn("placement_collision", message)
        self.assertIn('"x": 1', message)


class BulkReadToolTests(unittest.TestCase):
    def test_pagination_and_summary_queries(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_get_logic(limit=1, offset=2, summary=True)
            server.eikon_get_program(summary=True)
            server.eikon_get_program_netlist(summary=True)
        finally:
            server._json = original
        self.assertIn("limit=1", seen[0][1])
        self.assertIn("offset=2", seen[0][1])
        self.assertIn("summary=true", seen[0][1])
        self.assertIn("summary=true", seen[1][1])
        self.assertIn("summary=true", seen[2][1])


class SingleItemReadTests(unittest.TestCase):
    def test_request_construction(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_get_wire("wire001")
            server.eikon_get_figure(0)
            server.eikon_get_label("label001")
        finally:
            server._json = original
        self.assertEqual(seen[0], ("GET", "/v1/wires/wire001?scope=root", None))
        self.assertEqual(seen[1], ("GET", "/v1/figures/0?scope=root", None))
        self.assertEqual(seen[2], ("GET", "/v1/labels/label001?scope=root", None))


class AddMicroblockToolTests(unittest.TestCase):
    def test_reference_name_is_merged_into_properties(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_add_microblock(
                "bbi",
                reference_name="oat",
                properties={"description": "test"},
            )
        finally:
            server._json = original
        self.assertEqual(
            seen[-1][2]["properties"],
            {"description": "test", "reference name": "oat"},
        )

    def test_properties_reference_name_is_preserved_without_override(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_add_microblock(
                "bbi",
                properties={"reference name": "oat", "description": "test"},
            )
        finally:
            server._json = original
        self.assertEqual(
            seen[-1][2]["properties"],
            {"reference name": "oat", "description": "test"},
        )

    def test_reference_name_overrides_case_variant(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_add_microblock(
                "bbi",
                reference_name="oat",
                properties={"Reference Name": "old", "description": "test"},
            )
        finally:
            server._json = original
        self.assertEqual(
            seen[-1][2]["properties"],
            {"description": "test", "reference name": "oat"},
        )


class UpdateMicroblockToolTests(unittest.TestCase):
    def test_reference_name_overrides_properties_case_variant(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_update_microblock(
                "a",
                reference_name="oat",
                properties={"Reference Name": "old", "description": "test"},
            )
        finally:
            server._json = original
        self.assertEqual(seen[-1][0], "PATCH")
        self.assertEqual(
            seen[-1][2]["properties"],
            {"description": "test"},
        )
        self.assertEqual(seen[-1][2]["referenceName"], "oat")


class EditOrderToolTests(unittest.TestCase):
    def test_edit_order_request_construction(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_get_edit_order()
            server.eikon_set_edit_order(["a", 2, {"referenceName": "b"}])
            server.eikon_move_edit_order("a", position=2)
        finally:
            server._json = original

        self.assertEqual(seen[0][0], "GET")
        self.assertIn("/v1/program/edit-order", seen[0][1])
        self.assertEqual(
            seen[1],
            (
                "PUT",
                "/v1/program/edit-order?includeFields=true&includeProperties=false",
                {"order": ["a", 2, {"referenceName": "b"}]},
            ),
        )
        self.assertEqual(
            seen[2],
            ("POST", "/v1/program/edit-order/move?includeFields=true&includeProperties=false", {"microblock": "a", "position": 2}),
        )

    def test_move_requires_one_selector(self) -> None:
        with self.assertRaises(server.ToolError):
            server.eikon_move_edit_order("a")


class EditOrderGroupToolTests(unittest.TestCase):
    def test_request_construction(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_get_edit_order_groups()
            server.eikon_set_edit_order_groups({"A": ["a"]})
        finally:
            server._json = original
        self.assertEqual(seen[0], ("GET", "/v1/program/edit-order/groups", None))
        self.assertEqual(
            seen[1],
            ("PUT", "/v1/program/edit-order/groups", {"groups": {"A": ["a"]}}),
        )


class DocumentToolTests(unittest.TestCase):
    def test_request_construction(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_list_documents()
            server.eikon_open_program("C:/x.equipment", save_current=False, discard_current=True)
            server.eikon_close_program(save=False, discard=True)
            server.eikon_open_program("C:/y.equipment", discard_current=True)
            server.eikon_close_program(discard=True)
        finally:
            server._json = original
        self.assertEqual(seen[0], ("GET", "/v1/program/documents", None))
        self.assertEqual(seen[1][0], "POST")
        self.assertEqual(seen[1][1], "/v1/program/open")
        self.assertFalse(seen[1][2]["saveCurrent"])
        self.assertTrue(seen[1][2]["discardCurrent"])
        self.assertEqual(seen[2], ("POST", "/v1/program/close", {"save": False, "discard": True}))
        self.assertNotIn("saveCurrent", seen[3][2])
        self.assertTrue(seen[3][2]["discardCurrent"])
        self.assertEqual(seen[4], ("POST", "/v1/program/close", {"discard": True}))

    def test_conflicting_save_and_discard_flags_are_rejected(self) -> None:
        with self.assertRaises(server.ToolError):
            server.eikon_open_program(
                "C:/x.equipment", save_current=True, discard_current=True
            )
        with self.assertRaises(server.ToolError):
            server.eikon_close_program(save=True, discard=True)


class LayoutToolTests(unittest.TestCase):
    def test_request_construction(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_move_layout([
                server.LayoutMove(kind="microblock", id="a", x=1, y=2),
                server.LayoutMove(kind="label", id="l", x=3, y=4),
            ])
        finally:
            server._json = original
        self.assertEqual(seen[0][0], "POST")
        self.assertEqual(seen[0][1], "/v1/layout/move")
        self.assertEqual(seen[0][2]["moves"][0], {"kind": "microblock", "id": "a", "x": 1, "y": 2})
        self.assertTrue(seen[0][2]["stageLabels"])


class UpdateValidationTests(unittest.TestCase):
    def test_rejects_empty_mutations(self) -> None:
        with self.assertRaises(server.ToolError):
            server.eikon_move_layout([])
        with self.assertRaises(server.ToolError):
            server.eikon_update_microblock("a")
        with self.assertRaises(server.ToolError):
            server.eikon_update_figure("f", FigureUpdate())
        with self.assertRaises(server.ToolError):
            server.eikon_update_label("l")
        with self.assertRaises(server.ToolError):
            server.eikon_simulation_set_values([])


class SimulationSettingsTests(unittest.TestCase):
    def test_requires_at_least_one_setting(self) -> None:
        with self.assertRaises(server.ToolError):
            server.eikon_simulation_settings()

    def test_forwards_start_time_and_rejects_ambiguous_start(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_simulation_settings(
                step_every_ms=250,
                communications_ok=False,
                start_time="2026-01-01T08:00:00Z",
            )
            server.eikon_simulation_settings(start_time_millis=1234567890)
            server.eikon_simulation_start(start_time_millis=1234567890)
        finally:
            server._json = original
        self.assertEqual(
            seen[0][2],
            {
                "stepEveryMs": 250,
                "communicationsOk": False,
                "startTime": "2026-01-01T08:00:00Z",
            },
        )
        self.assertEqual(seen[1][2], {"startTimeMillis": 1234567890})
        self.assertEqual(seen[2][2]["startTimeMillis"], 1234567890)
        with self.assertRaises(server.ToolError):
            server.eikon_simulation_settings(
                start_time="2026-01-01T08:00:00Z",
                start_time_millis=1234567890,
            )
        with self.assertRaises(server.ToolError):
            server.eikon_simulation_start(
                start_time="2026-01-01T08:00:00Z",
                start_time_millis=1234567890,
            )


if __name__ == "__main__":
    unittest.main()
