"""Unit tests for the MCP JSON-RPC 2.0 stdio server and CLI."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from patent_jdih_mcp.cli import main as cli_main
from patent_jdih_mcp.connectors import build_default_index
from patent_jdih_mcp.mcp_server import MCPServer


class TestMCPServerAndCLI(unittest.TestCase):
    def setUp(self) -> None:
        self.index = build_default_index()
        self.server = MCPServer(self.index)

    def test_initialize_and_capabilities(self) -> None:
        resp = self.server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertIsNotNone(resp)
        assert resp is not None
        self.assertEqual(resp["id"], 1)
        self.assertIn("tools", resp["result"]["capabilities"])
        self.assertEqual(resp["result"]["serverInfo"]["name"], "patent-jdih-regulation-mcp")

        notif = self.server.handle_request({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.assertIsNone(notif)

    def test_tools_list_and_call_search_and_get(self) -> None:
        tools_resp = self.server.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert tools_resp is not None
        tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
        self.assertEqual(
            tool_names,
            {
                "search_patents",
                "search_jdih_regulations",
                "get_document",
                "cross_reference_compliance",
                "ingest_documents",
            },
        )

        search_resp = self.server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "search_jdih_regulations",
                    "arguments": {"query": "sumber daya genetik", "reg_type": "UU"},
                },
            }
        )
        assert search_resp is not None
        result = search_resp["result"]
        self.assertFalse(result["isError"])
        self.assertGreaterEqual(result["structuredContent"]["count"], 1)

        doc_resp = self.server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "get_document",
                    "arguments": {"doc_id": "PAT-IDS000006789"},
                },
            }
        )
        assert doc_resp is not None
        self.assertFalse(doc_resp["result"]["isError"])
        self.assertEqual(doc_resp["result"]["structuredContent"]["jurisdiction"], "ID")

    def test_tools_call_ingest_and_cross_reference(self) -> None:
        ingest_resp = self.server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {
                    "name": "ingest_documents",
                    "arguments": {
                        "records": [
                            {
                                "doc_type": "patent",
                                "publication_number": "IDP000095001",
                                "title": "Sistem Deteksi Kebocoran Data Pribadi Menggunakan AI",
                                "abstract": "Algoritma pemrosesan data pribadi dengan enkripsi homomorfik.",
                                "ipc_classes": ["G06N20/00", "G06F21/62"],
                                "technical_domains": ["artificial intelligence", "data pribadi"],
                            }
                        ]
                    },
                },
            }
        )
        assert ingest_resp is not None
        self.assertFalse(ingest_resp["result"]["isError"])
        self.assertEqual(ingest_resp["result"]["structuredContent"]["ingested"]["patents_added"], 1)

        xref_resp = self.server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {
                    "name": "cross_reference_compliance",
                    "arguments": {"patent_id": "PAT-IDP000095001", "limit": 5},
                },
            }
        )
        assert xref_resp is not None
        matches = xref_resp["result"]["structuredContent"]["matches"]
        self.assertTrue(any(m["regulation_id"] == "JDIH-UU-27-2022" for m in matches))

    def test_resources_and_prompts_and_error_handling(self) -> None:
        res_list = self.server.handle_request({"jsonrpc": "2.0", "id": 7, "method": "resources/list"})
        assert res_list is not None
        uris = {r["uri"] for r in res_list["result"]["resources"]}
        self.assertIn("connector://stats", uris)
        self.assertIn("jdih://JDIH-UU-13-2016", uris)

        res_read = self.server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 8,
                "method": "resources/read",
                "params": {"uri": "jdih://JDIH-UU-13-2016"},
            }
        )
        assert res_read is not None
        payload = json.loads(res_read["result"]["contents"][0]["text"])
        self.assertEqual(payload["reg_number"], "13")

        prompt_resp = self.server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 9,
                "method": "prompts/get",
                "params": {
                    "name": "patent_jdih_compliance_review",
                    "arguments": {"patent_id": "PAT-IDP000084105"},
                },
            }
        )
        assert prompt_resp is not None
        self.assertIn("PAT-IDP000084105", prompt_resp["result"]["messages"][0]["content"]["text"])

        bad_method = self.server.handle_request({"jsonrpc": "2.0", "id": 10, "method": "nonexistent"})
        assert bad_method is not None
        self.assertEqual(bad_method["error"]["code"], -32601)

    def test_stdio_stream_loop_handles_parse_error_and_ping(self) -> None:
        stdin = io.StringIO('not-valid-json\n{"jsonrpc":"2.0","id":11,"method":"ping"}\n')
        stdout = io.StringIO()
        self.server.serve_streams(stdin=stdin, stdout=stdout)
        lines = [json.loads(line) for line in stdout.getvalue().strip().splitlines()]
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0]["error"]["code"], -32700)
        self.assertEqual(lines[1]["id"], 11)
        self.assertEqual(lines[1]["result"], {})

    def test_cli_commands_and_db_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "cli.sqlite"
            bundle = Path(__file__).resolve().parent.parent / "data" / "sample_bundle.json"

            out = io.StringIO()
            with redirect_stdout(out):
                rc = cli_main(["--db", str(db_path), "ingest", str(bundle)])
            self.assertEqual(rc, 0)
            ingested = json.loads(out.getvalue())
            self.assertEqual(ingested["stats"]["patent_count"], 6)

            out_search = io.StringIO()
            with redirect_stdout(out_search):
                rc2 = cli_main(["--db", str(db_path), "search", "udang", "--kind", "patent", "--json"])
            self.assertEqual(rc2, 0)
            hits = json.loads(out_search.getvalue())
            self.assertEqual(hits[0]["doc_id"], "PAT-IDP000091204")

            out_xref = io.StringIO()
            with redirect_stdout(out_xref):
                rc3 = cli_main(["--db", str(db_path), "cross-ref", "--patent-id", "PAT-IDP000089412", "--json"])
            self.assertEqual(rc3, 0)
            xref_hits = json.loads(out_xref.getvalue())
            self.assertGreaterEqual(len(xref_hits), 1)


if __name__ == "__main__":
    unittest.main()
