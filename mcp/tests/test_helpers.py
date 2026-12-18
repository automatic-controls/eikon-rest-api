from __future__ import annotations

import asyncio
import json
import os
import re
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

    def test_update_figure_preserves_explicit_null_fill_pattern(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_update_figure("f1", FigureUpdate(fill_pattern=None))
        finally:
            server._json = original
        self.assertEqual(seen[0][0], "PATCH")
        self.assertEqual(seen[0][1], "/v1/figures/f1?scope=root")
        self.assertEqual(seen[0][2], {"fillPattern": None})

    def test_new_figure_fields_and_point_type(self) -> None:
        spec = FigureSpec(
            type="point",
            foreground="#ff0000",
        )
        self.assertEqual(spec.model_dump(by_alias=True, exclude_none=True)["type"], "point")
        update = FigureUpdate(
            width=20,
            height=10,
            fill_pattern="solid",
            line_pattern="2",
            transparent_background=False,
            glyph_set="wafer",
            direction="vertical",
        )
        dumped = update.model_dump(by_alias=True, exclude_none=True)
        self.assertEqual(dumped["fillPattern"], "solid")
        self.assertEqual(dumped["linePattern"], "2")
        self.assertFalse(dumped["transparentBackground"])
        self.assertEqual(dumped["glyphSet"], "wafer")
        self.assertEqual(dumped["direction"], "vertical")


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
        self.assertEqual(quote_id("."), "%2E")
        self.assertEqual(quote_id(".."), "%2E%2E")

    def test_partial_api_override_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory, patch.dict(
            os.environ, {"EIKON_API_URL": "http://127.0.0.1:4321"}, clear=True
        ):
            client = EikonClient(handshake_path=Path(directory) / "handshake.json")
            try:
                with self.assertRaises(EikonApiError):
                    client._discover()
            finally:
                client.close()

    def test_timeout_is_reported_separately_from_connection_failure(self) -> None:
        import httpx

        client = EikonClient(base_url="http://127.0.0.1:4321", token="token")
        try:
            with patch.object(
                client._client,
                "request",
                side_effect=httpx.ReadTimeout("timed out"),
            ):
                with self.assertRaises(EikonApiError) as raised:
                    client.request("GET", "/v1/status")
            self.assertIn("Timed out", str(raised.exception))
            self.assertIn("may still complete", str(raised.exception))
        finally:
            client.close()

    def test_encode_scope_accepts_root_active_and_nested(self) -> None:
        self.assertEqual(encode_scope(None), "root")
        self.assertEqual(encode_scope(" ROOT "), "root")
        self.assertEqual(encode_scope("ACTIVE"), "active")
        self.assertEqual(encode_scope("root/custom1"), "root/custom1")
        self.assertEqual(encode_scope(" ROOT / Custom One / inner "), "root/Custom%20One/inner")
        for invalid in ("all", "active/custom", "root/", "root/a//b"):
            with self.subTest(scope=invalid), self.assertRaises(ValueError):
                encode_scope(invalid)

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


class SkillDocumentTests(unittest.TestCase):
    def test_skills_match_bundled_copies(self) -> None:
        skills = Path(__file__).resolve().parents[2] / "skills"
        if not skills.is_dir():
            self.skipTest("skills directory not present")
        root_docs = {
            path.parent.name: path.read_text(encoding="utf-8")
            for path in sorted(skills.glob("*/SKILL.md"))
        }
        bundled = {skill["name"]: skill["markdown"] for skill in server._SKILLS}
        self.assertEqual(set(root_docs), set(bundled))
        for name, markdown in root_docs.items():
            with self.subTest(skill=name):
                self.assertEqual(
                    markdown,
                    bundled[name],
                    f"skills/{name}/SKILL.md is out of sync with the bundled copy",
                )

    def test_skill_frontmatter_handles_bom_and_rejects_duplicate_keys(self) -> None:
        sample = "\ufeff---\nname: test-skill\ndescription: \"test: description\"\n---\n\n# Test\n"
        self.assertEqual(
            server._parse_skill_document(sample),
            ("test-skill", "test: description", "Test"),
        )
        duplicate = "---\nname: a\nname: b\ndescription: x\n---\n# A\n"
        with self.assertRaises(ValueError):
            server._parse_skill_document(duplicate)

    def test_skill_metadata_and_references(self) -> None:
        tools = {tool.name for tool in asyncio.run(server.mcp.list_tools())}
        resources = {
            str(resource.uri) for resource in asyncio.run(server.mcp.list_resources())
        }
        self.assertTrue(server._SKILLS)
        for skill in server._SKILLS:
            with self.subTest(skill=skill["name"]):
                name, description, title = server._parse_skill_document(
                    skill["markdown"]
                )
                self.assertEqual(name, skill["name"])
                self.assertRegex(name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertLessEqual(len(name), 64)
                self.assertLessEqual(len(description), 1024)
                self.assertTrue(description.strip())
                self.assertTrue(title.strip())
                tool_refs = set(
                    re.findall(r"\beikon_[a-z0-9_]+\b", skill["markdown"])
                )
                self.assertTrue(tool_refs)
                self.assertEqual(
                    tool_refs - tools,
                    set(),
                    f"unknown tool reference(s) in {name}",
                )
                resource_refs = set(
                    re.findall(r"eikon://[A-Za-z0-9._/-]+", skill["markdown"])
                )
                self.assertEqual(
                    resource_refs - resources,
                    set(),
                    f"unknown resource reference(s) in {name}",
                )

    def test_skill_prompts_and_resources(self) -> None:
        expected = {skill["name"] for skill in server._SKILLS}
        prompts = asyncio.run(server.mcp.list_prompts())
        self.assertEqual(expected, {prompt.name for prompt in prompts})
        resources = {
            str(resource.uri) for resource in asyncio.run(server.mcp.list_resources())
        }
        self.assertIn("eikon://skills", resources)
        self.assertIn("eikon://skills", server.mcp.instructions)
        for skill in server._SKILLS:
            with self.subTest(skill=skill["name"]):
                self.assertIn(skill["name"], server.mcp.instructions)
                resource_uri = f"eikon://skills/{skill['name']}"
                self.assertIn(resource_uri, resources)
                contents = asyncio.run(server.mcp.read_resource(resource_uri))
                self.assertEqual(
                    "\n".join(part.content for part in contents),
                    skill["markdown"],
                )
                prompt_result = asyncio.run(
                    server.mcp.get_prompt(skill["name"])
                )
                self.assertEqual(len(prompt_result.messages), 1)
                message = prompt_result.messages[0]
                content = message.content
                text = content.text if hasattr(content, "text") else str(content)
                self.assertIn(skill["markdown"], text)
        index = server.eikon_skills_index_resource()
        for skill in server._SKILLS:
            self.assertIn(f"eikon://skills/{skill['name']}", index)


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
            server.eikon_get_edit_order(scope="root/custom1")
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
        self.assertEqual(
            seen[3],
            (
                "GET",
                "/v1/program/edit-order?includeFields=true&includeProperties=false&includeItems=true&scope=root/custom1",
                None,
            ),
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


class ProgramSettingsToolTests(unittest.TestCase):
    def test_settings_and_new_program_requests(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_get_program_settings()
            server.eikon_update_program_settings(
                description="hi",
                execution_rate=500,
                use_unitary_naming=True,
            )
            server.eikon_new_program(
                description="new", metric=True, discard_current=True
            )
        finally:
            server._json = original
        self.assertEqual(seen[0], ("GET", "/v1/program/settings", None))
        self.assertEqual(seen[1][0], "PATCH")
        self.assertEqual(
            seen[1][2],
            {"description": "hi", "executionRate": 500, "useUnitaryNaming": True},
        )
        self.assertEqual(seen[2][0], "POST")
        self.assertEqual(seen[2][1], "/v1/program/new")
        self.assertTrue(seen[2][2]["discardCurrent"])
        self.assertTrue(seen[2][2]["metric"])

    def test_new_program_validation(self) -> None:
        with self.assertRaises(server.ToolError):
            server.eikon_update_program_settings()
        with self.assertRaises(server.ToolError):
            server.eikon_new_program(make_active=False)
        with self.assertRaises(server.ToolError):
            server.eikon_new_program(save_current=True, discard_current=True)


class BulkPropertyToolTests(unittest.TestCase):
    def test_bulk_update_request_construction(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_bulk_update_properties(
                updates=[
                    server.BulkPropertyUpdate(
                        microblock="b1",
                        property="display name",
                        value="x",
                        expected_value="old",
                    )
                ],
                scope="root/custom1",
            )
            server.eikon_bulk_update_properties(
                microblocks=["a", "b"], properties={"active text": "ON"}, atomic=False
            )
            server.eikon_get_microblock_type_properties("bbi")
            server.eikon_get_microblock_properties("b1")
        finally:
            server._json = original
        self.assertEqual(
            seen[0],
            (
                "POST",
                "/v1/properties/bulk?scope=root/custom1",
                {
                    "updates": [
                        {
                            "microblock": "b1",
                            "property": "display name",
                            "value": "x",
                            "expectedValue": "old",
                        }
                    ],
                    "atomic": True,
                },
            ),
        )
        self.assertEqual(
            seen[1][2],
            {
                "microblocks": ["a", "b"],
                "properties": {"active text": "ON"},
                "atomic": False,
            },
        )
        self.assertEqual(
            seen[2][1], "/v1/microblock-types/bbi/properties?scope=root"
        )
        self.assertEqual(
            seen[3][1], "/v1/microblocks/b1/properties?scope=root"
        )

    def test_bulk_update_rejects_ambiguous_or_empty_input(self) -> None:
        with self.assertRaises(server.ToolError):
            server.eikon_bulk_update_properties()
        with self.assertRaises(server.ToolError):
            server.eikon_bulk_update_properties(
                updates=[],
                microblocks=["a"],
                properties={"a": "b"},
            )


class SearchToolTests(unittest.TestCase):
    def test_find_and_replace_request_construction(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_find("needle", regex=True, scope="root/custom1")
            server.eikon_replace(
                "(a)", "$1b", regex=True, whole_text=True, apply=True
            )
        finally:
            server._json = original
        self.assertEqual(seen[0][0], "POST")
        self.assertEqual(seen[0][1], "/v1/find?scope=root/custom1")
        self.assertTrue(seen[0][2]["regex"])
        self.assertTrue(seen[0][2]["includeNested"])
        self.assertEqual(seen[1][1], "/v1/replace?scope=root")
        self.assertTrue(seen[1][2]["apply"])
        self.assertTrue(seen[1][2]["wholeText"])
        self.assertEqual(seen[1][2]["replacement"], "$1b")

    def test_empty_queries_are_rejected(self) -> None:
        with self.assertRaises(server.ToolError):
            server.eikon_find("")
        with self.assertRaises(server.ToolError):
            server.eikon_replace("", "x")


class RnetAndLogicToolTests(unittest.TestCase):
    def test_rnet_requests(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_get_rnet_menu_order()
            server.eikon_set_rnet_menu_order(
                order=["a1", "a2"],
                show_first_value_for_10_seconds=False,
                screen_options=[
                    server.RnetScreenOption(
                        microblock="a1",
                        screen="info",
                        selected=True,
                        display_name_key="key",
                    )
                ],
            )
        finally:
            server._json = original
        self.assertEqual(seen[0], ("GET", "/v1/program/rnet-menu-order", None))
        self.assertEqual(
            seen[1][2],
            {
                "order": ["a1", "a2"],
                "showFirstValueFor10Seconds": False,
                "screenOptions": [
                    {
                        "microblock": "a1",
                        "screen": "info",
                        "selected": True,
                        "displayNameKey": "key",
                    }
                ],
            },
        )

    def test_rnet_rejects_empty_update(self) -> None:
        with self.assertRaises(server.ToolError):
            server.eikon_set_rnet_menu_order()

    def test_symbol_duplicate_delete_and_figure_order(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_export_symbol(
                "C:/tmp/s.logicsymbol", selected_only=True, scope="root/c1"
            )
            server.eikon_duplicate_logic(
                items=[server.SelectionItem(kind="microblock", id="b1")],
                x=10,
                y=20,
            )
            server.eikon_delete_logic_items(
                [server.SelectionItem(kind="wire", id="wire001")]
            )
            server.eikon_get_figure_order(scope="root/c1")
            server.eikon_set_figure_order(figure="text001", action="front")
            server.eikon_set_figure_order(order=["a", "b"])
            server.eikon_update_wire(
                "wire001", [server.Point(x=1, y=2), server.Point(x=1, y=8)]
            )
            server.eikon_get_inner_logic("custom1")
            server.eikon_refresh_microblock("custom1")
        finally:
            server._json = original
        self.assertEqual(seen[0][0], "POST")
        self.assertEqual(seen[0][1], "/v1/symbols/export?scope=root/c1")
        self.assertTrue(seen[0][2]["selectedOnly"])
        self.assertEqual(seen[1][0], "POST")
        self.assertEqual(seen[1][1], "/v1/logic/duplicate?scope=root")
        self.assertEqual(seen[1][2]["items"], [{"kind": "microblock", "id": "b1"}])
        self.assertEqual(seen[2][1], "/v1/logic/delete?scope=root")
        self.assertEqual(seen[3][1], "/v1/figures/order?scope=root/c1")
        self.assertEqual(seen[4][2], {"figure": "text001", "action": "front"})
        self.assertEqual(seen[5][2], {"order": ["a", "b"]})
        self.assertEqual(seen[6][0], "PATCH")
        self.assertEqual(
            seen[6][2], {"points": [{"x": 1, "y": 2}, {"x": 1, "y": 8}]}
        )
        self.assertEqual(
            seen[7][1],
            "/v1/microblocks/custom1/logic?scope=root&includeProperties=false",
        )
        self.assertEqual(
            seen[8], ("POST", "/v1/microblocks/custom1/refresh?scope=root", {})
        )

    def test_duplicate_and_figure_order_validation(self) -> None:
        with self.assertRaises(server.ToolError):
            server.eikon_duplicate_logic()
        with self.assertRaises(server.ToolError):
            server.eikon_duplicate_logic(
                items=[server.SelectionItem(kind="microblock", id="a")],
                all_items=True,
            )
        with self.assertRaises(server.ToolError):
            server.eikon_set_figure_order()
        with self.assertRaises(server.ToolError):
            server.eikon_set_figure_order(order=["a"], figure="a", action="front")


class ProgramMetadataToolTests(unittest.TestCase):
    def test_data_general_translations_protocol_and_graphics(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_list_program_data()
            server.eikon_get_program_data("blob")
            server.eikon_set_program_data("blob", "aGVsbG8=")
            server.eikon_delete_program_data("blob")
            server.eikon_get_general_properties()
            server.eikon_set_general_properties({"a": "1", "b": None})
            server.eikon_delete_general_property("a.key")
            server.eikon_list_translations()
            server.eikon_get_translations("fr")
            server.eikon_set_translations("fr", {"hello": "bonjour"})
            server.eikon_delete_translations("fr")
            server.eikon_get_program_protocol_mapping(
                "program id", ["a b", "c"]
            )
            server.eikon_set_program_protocol_mapping(
                "self doc string", {"a": "1"}
            )
            server.eikon_get_microblock_protocol_mapping(
                "b1", "lon", index=2, properties=["snvt"], scope="root/c1"
            )
            server.eikon_set_microblock_protocol_mapping(
                "b1", "n2", {"address": "1"}
            )
            server.eikon_get_program_graphic_properties()
            server.eikon_set_program_graphic_properties("note")
            server.eikon_get_microblock_graphic_properties("b1")
            server.eikon_set_microblock_graphic_properties(
                "b1",
                [
                    server.GraphicPropertyUpdate(
                        gql=".display-name", comment="c", selected=True
                    )
                ],
            )
        finally:
            server._json = original
        self.assertEqual(
            [entry[:2] for entry in seen[:4]],
            [
                ("GET", "/v1/program/data"),
                ("GET", "/v1/program/data/blob"),
                ("PUT", "/v1/program/data/blob"),
                ("DELETE", "/v1/program/data/blob"),
            ],
        )
        self.assertEqual(seen[2][2], {"data": "aGVsbG8="})
        self.assertEqual(
            seen[5][2], {"properties": {"a": "1", "b": None}}
        )
        self.assertEqual(
            seen[6], ("DELETE", "/v1/program/general-properties/a.key", None)
        )
        self.assertEqual(seen[8][1], "/v1/program/translations/fr")
        self.assertEqual(
            seen[9][2], {"translations": {"hello": "bonjour"}}
        )
        self.assertEqual(
            seen[11][1],
            "/v1/program/protocol-mapping?protocol=lon&option=program+id&properties=a+b%2Cc",
        )
        self.assertEqual(
            seen[12][2], {"properties": {"a": "1"}}
        )
        self.assertEqual(seen[13][0], "GET")
        self.assertIn("scope=root/c1", seen[13][1])
        self.assertIn("index=2", seen[13][1])
        self.assertIn("properties=snvt", seen[13][1])
        self.assertEqual(seen[14][0], "PATCH")
        self.assertEqual(seen[15], ("GET", "/v1/program/graphic-properties", None))
        self.assertEqual(
            seen[16], ("PATCH", "/v1/program/graphic-properties", {"comments": "note"})
        )
        self.assertEqual(
            seen[18][2],
            {
                "properties": [
                    {"gql": ".display-name", "selected": True, "comment": "c"}
                ]
            },
        )

    def test_protocol_mapping_scope_is_encoded_once(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_get_microblock_protocol_mapping(
                "b 1", "lon", scope="root/Custom One"
            )
        finally:
            server._json = original
        self.assertEqual(
            seen[0][1],
            "/v1/microblocks/b%201/protocol-mapping"
            "?scope=root/Custom%20One&protocol=lon",
        )

    def test_groups_and_selection_requests(self) -> None:
        seen = []
        original = server._json
        server._json = lambda method, path, body=None: (
            seen.append((method, path, body)) or {}
        )
        try:
            server.eikon_get_groups()
            server.eikon_create_group(
                [server.SelectionItem(kind="microblock", id="a1")],
                group_type="certified",
                regulations=server.GroupRegulations(
                    name="Cert", certification_name="ID", type="Title24"
                ),
            )
            server.eikon_ungroup(
                [server.SelectionItem(kind="microblock", id="a1")], group_type="all"
            )
            server.eikon_update_certified_group(
                [server.SelectionItem(kind="microblock", id="a1")],
                server.GroupRegulations(name="Cert B"),
            )
            server.eikon_set_selection(
                [server.SelectionItem(kind="microblock", id="a1")],
                include_properties=True,
            )
            server.eikon_set_selection(clear=True)
        finally:
            server._json = original
        self.assertEqual(seen[0], ("GET", "/v1/groups?scope=root", None))
        self.assertEqual(seen[1][2]["type"], "certified")
        self.assertEqual(
            seen[1][2]["regulations"],
            {"certificationName": "ID", "name": "Cert", "type": "Title24"},
        )
        self.assertEqual(seen[2][2]["type"], "all")
        self.assertEqual(seen[3][0], "PATCH")
        self.assertEqual(seen[3][1], "/v1/groups/certified?scope=root")
        self.assertEqual(seen[4][1], "/v1/selection?scope=active")
        self.assertTrue(seen[4][2]["includeProperties"])
        self.assertEqual(
            seen[5][2], {"clear": True, "includeProperties": False}
        )

    def test_group_and_selection_validation(self) -> None:
        with self.assertRaises(server.ToolError):
            server.eikon_create_group([])
        with self.assertRaises(server.ToolError):
            server.eikon_create_group(
                [server.SelectionItem(kind="microblock", id="a")],
                regulations=server.GroupRegulations(name="x"),
            )
        with self.assertRaises(server.ToolError):
            server.eikon_set_selection()
        with self.assertRaises(server.ToolError):
            server.eikon_set_selection(
                [server.SelectionItem(kind="microblock", id="a")], clear=True
            )


class AdditionalToolCoverageTests(unittest.TestCase):
    def test_reference_resource_tools(self) -> None:
        ocl = server.eikon_get_ocl_reference(query="functions")
        self.assertIn("markdown", ocl)
        api = server.eikon_get_api_internals(query="undo")
        self.assertIn("markdown", api)
        full_api = server.eikon_get_api_internals(full=True)
        self.assertIn("markdown", full_api)
        self.assertGreater(len(server.eikon_microblock_reference_resource()), 1000)
        self.assertGreater(len(server.eikon_ocl_reference_resource()), 1000)
        self.assertGreater(len(server.eikon_api_internals_resource()), 1000)

    def test_read_and_delete_tool_requests(self) -> None:
        seen = []
        original = server._json

        def fake_json(method, path, body=None):
            seen.append((method, path, body))
            if path.startswith("/v1/types"):
                return {"types": [{"id": "bbi"}, {"id": "unknown-type"}]}
            return {}

        server._json = fake_json
        try:
            server.eikon_status()
            types = server.eikon_list_microblock_types(scope="root/c1")
            server.eikon_get_selection(scope="root", include_properties=True)
            server.eikon_get_microblock(42, scope="root/c1")
            server.eikon_delete_microblock("m1", scope="root")
            server.eikon_connect(
                "p1", "8", "b1", 0, wire_type="binary", scope="root"
            )
            server.eikon_delete_wire("w1", scope="root")
            server.eikon_add_figure(
                FigureSpec(type="point", x=3, y=4, foreground="#ff0000")
            )
            server.eikon_delete_figure("f1", scope="root")
            server.eikon_add_label("SUPPLY", x=1, y=2, input=False)
            server.eikon_delete_label("label001", scope="root")
            server.eikon_import_symbol("/tmp/x.logicsymbol", x=10, y=20)
            server.eikon_save()
            server.eikon_save("C:/tmp/out.equipment")
            server.eikon_validate()
            server.eikon_undo()
            server.eikon_redo()
        finally:
            server._json = original

        self.assertEqual(seen[0], ("GET", "/v1/status", None))
        self.assertEqual(seen[1], ("GET", "/v1/types?scope=root/c1", None))
        self.assertEqual(types["types"][0]["typeId"], "bbi")
        self.assertEqual(types["types"][0]["displayName"], "BACnet Binary Input")
        self.assertGreater(types["types"][0]["propertyCount"], 0)
        self.assertEqual(types["types"][1]["displayName"], "unknown-type")
        self.assertEqual(types["items"], types["types"])
        self.assertEqual(
            seen[2], ("GET", "/v1/selection?scope=root&includeProperties=true", None)
        )
        self.assertEqual(seen[3], ("GET", "/v1/microblocks/42?scope=root/c1", None))
        self.assertEqual(seen[4], ("DELETE", "/v1/microblocks/m1?scope=root", None))
        self.assertEqual(seen[5][0], "POST")
        self.assertEqual(seen[5][1], "/v1/wires?scope=root")
        self.assertEqual(
            seen[5][2],
            {
                "from": {"microblock": "p1", "receptacle": "8"},
                "to": {"microblock": "b1", "receptacle": 0},
                "wireType": "binary",
            },
        )
        self.assertEqual(seen[6], ("DELETE", "/v1/wires/w1?scope=root", None))
        self.assertEqual(seen[7][0], "POST")
        self.assertEqual(seen[7][1], "/v1/figures?scope=root")
        self.assertEqual(
            seen[7][2], {"type": "point", "x": 3, "y": 4, "foreground": "#ff0000"}
        )
        self.assertEqual(seen[8], ("DELETE", "/v1/figures/f1?scope=root", None))
        self.assertEqual(seen[9][0], "POST")
        self.assertEqual(seen[9][1], "/v1/labels?scope=root")
        self.assertEqual(
            seen[9][2], {"name": "SUPPLY", "x": 1, "y": 2, "input": False}
        )
        self.assertEqual(seen[10], ("DELETE", "/v1/labels/label001?scope=root", None))
        self.assertEqual(seen[11][0], "POST")
        self.assertEqual(seen[11][1], "/v1/symbols?scope=root")
        self.assertEqual(
            seen[11][2], {"path": "/tmp/x.logicsymbol", "x": 10, "y": 20}
        )
        self.assertEqual(seen[12], ("POST", "/v1/save", {}))
        self.assertEqual(
            seen[13], ("POST", "/v1/save", {"path": "C:/tmp/out.equipment"})
        )
        self.assertEqual(seen[14], ("GET", "/v1/errors", None))
        self.assertEqual(seen[15], ("POST", "/v1/undo", None))
        self.assertEqual(seen[16], ("POST", "/v1/redo", None))

    def test_render_png_and_simulation_requests(self) -> None:
        seen_json = []
        seen_png = []
        original_json = server._json
        original_png = server._png
        server._json = lambda method, path, body=None: (
            seen_json.append((method, path, body)) or {}
        )
        server._png = lambda path: (seen_png.append(path) or b"png-bytes")
        try:
            image = server.eikon_render_png(
                scope="root/c1",
                crop=False,
                transparent=False,
                background="white",
                max_width=120,
                max_height=80,
                max_pixels=10000,
                padding=4,
            )
            server.eikon_simulation_status()
            server.eikon_simulation_step()
            server.eikon_simulation_run()
            server.eikon_simulation_stop()
            server.eikon_simulation_end()
        finally:
            server._json = original_json
            server._png = original_png

        self.assertEqual(image.data, b"png-bytes")
        self.assertIn("scope=root/c1", seen_png[0])
        for part in (
            "crop=false",
            "transparent=false",
            "background=white",
            "maxWidth=120",
            "maxHeight=80",
            "maxPixels=10000",
            "padding=4",
        ):
            self.assertIn(part, seen_png[0])
        self.assertEqual(
            seen_json,
            [
                ("GET", "/v1/simulation", None),
                ("POST", "/v1/simulation/step", {}),
                ("POST", "/v1/simulation/run", {}),
                ("POST", "/v1/simulation/stop", {}),
                ("POST", "/v1/simulation/end", {}),
            ],
        )


if __name__ == "__main__":
    unittest.main()
