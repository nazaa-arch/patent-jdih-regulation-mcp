"""Model Context Protocol (MCP) JSON-RPC 2.0 stdio server."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, TextIO

from .connectors import (
    ConnectorError,
    cross_reference_patent_to_jdih,
    ingest_records,
)
from .index import PatentJdihIndex

PROTOCOL_VERSION = "2024-11-05"
SERVER_NAME = "patent-jdih-regulation-mcp"
SERVER_VERSION = "0.1.0"


class MCPServer:
    """Stdio MCP server exposing patent and Indonesian JDIH regulation tools."""

    def __init__(self, index: PatentJdihIndex, db_path: str | Path | None = None) -> None:
        self.index = index
        self.db_path = Path(db_path) if db_path else None

    def tool_definitions(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "search_patents",
                "description": (
                    "Search indexed patent disclosures (DJKI/WIPO/USPTO) by keywords, "
                    "jurisdiction, IPC class prefix, assignee, status, or filing year range."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search keywords or phrase."},
                        "jurisdiction": {"type": "string", "description": "e.g., ID, WO, US, EP."},
                        "ipc_prefix": {"type": "string", "description": "IPC prefix, e.g., G06N or A61K."},
                        "status": {"type": "string", "description": "e.g., Granted, Published, Pending."},
                        "assignee": {"type": "string", "description": "Substring match on assignee name."},
                        "year_from": {"type": "integer", "description": "Minimum filing year."},
                        "year_to": {"type": "integer", "description": "Maximum filing year."},
                        "limit": {"type": "integer", "default": 10, "minimum": 1, "maximum": 50},
                    },
                },
            },
            {
                "name": "search_jdih_regulations",
                "description": (
                    "Search Indonesian JDIH legal regulations (UU, PP, Perpres, Permen) "
                    "including statutory articles (Pasal) and applicability status."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Legal topic, pasal, or keyword."},
                        "reg_type": {"type": "string", "description": "UU, PP, Perpres, Permen, etc."},
                        "ministry_agency": {"type": "string", "description": "Issuing ministry or agency."},
                        "status": {"type": "string", "description": "Berlaku, Diubah Sebagian, Dicabut."},
                        "year_from": {"type": "integer"},
                        "year_to": {"type": "integer"},
                        "limit": {"type": "integer", "default": 10, "minimum": 1, "maximum": 50},
                    },
                },
            },
            {
                "name": "get_document",
                "description": "Retrieve the complete structured patent disclosure or JDIH regulation by doc_id.",
                "inputSchema": {
                    "type": "object",
                    "required": ["doc_id"],
                    "properties": {
                        "doc_id": {"type": "string", "description": "Document identifier (e.g., PAT-IDP000089412 or JDIH-UU-13-2016)."},
                    },
                },
            },
            {
                "name": "cross_reference_compliance",
                "description": (
                    "Cross-reference a patent disclosure or invention description + IPC classes against "
                    "Indonesian JDIH regulations to surface relevant statutory obligations and exclusions."
                ),
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "patent_id": {"type": "string", "description": "Indexed patent doc_id."},
                        "description": {"type": "string", "description": "Technical summary if not using patent_id."},
                        "ipc_classes": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Optional IPC classification codes.",
                        },
                        "limit": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
                    },
                },
            },
            {
                "name": "ingest_documents",
                "description": "Validate and index new patent or JDIH regulation JSON records into the connector.",
                "inputSchema": {
                    "type": "object",
                    "required": ["records"],
                    "properties": {
                        "records": {
                            "type": "array",
                            "items": {"type": "object"},
                            "description": "List of patent or JDIH JSON objects.",
                        },
                    },
                },
            },
        ]

    def list_resources(self) -> list[dict[str, Any]]:
        resources: list[dict[str, Any]] = [
            {
                "uri": "connector://stats",
                "name": "Index Statistics",
                "description": "Counts of indexed patents and JDIH regulations by jurisdiction and status.",
                "mimeType": "application/json",
            }
        ]
        for pat in self.index.list_patents():
            resources.append(
                {
                    "uri": f"patent://{pat.doc_id}",
                    "name": f"{pat.publication_number} - {pat.title}",
                    "description": f"Patent disclosure ({pat.jurisdiction}, {pat.status})",
                    "mimeType": "application/json",
                }
            )
        for reg in self.index.list_regulations():
            resources.append(
                {
                    "uri": f"jdih://{reg.doc_id}",
                    "name": reg.title,
                    "description": f"JDIH {reg.reg_type} {reg.reg_number}/{reg.year} ({reg.status})",
                    "mimeType": "application/json",
                }
            )
        return resources

    def read_resource(self, uri: str) -> dict[str, Any]:
        if uri == "connector://stats":
            text = json.dumps(self.index.stats(), indent=2, ensure_ascii=False)
            return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}

        if uri.startswith("patent://") or uri.startswith("jdih://"):
            doc_id = uri.split("://", 1)[1]
            doc = self.index.get_document(doc_id)
            if doc is None:
                raise ConnectorError(f"Resource not found: {uri}")
            text = json.dumps(doc.to_dict(), indent=2, ensure_ascii=False)
            return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}

        raise ConnectorError(f"Unsupported resource URI: {uri}")

    def list_prompts(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "patent_jdih_compliance_review",
                "description": (
                    "Structured IP + Indonesian regulatory review prompt combining patent claims "
                    "with applicable JDIH statutory provisions."
                ),
                "arguments": [
                    {"name": "patent_id", "description": "Indexed patent doc_id", "required": True},
                ],
            }
        ]

    def get_prompt(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        if name != "patent_jdih_compliance_review":
            raise ConnectorError(f"Unknown prompt: {name}")
        args = arguments or {}
        patent_id = str(args.get("patent_id") or "").strip()
        if not patent_id:
            raise ConnectorError("Prompt argument 'patent_id' is required.")
        doc = self.index.get_document(patent_id)
        if doc is None:
            raise ConnectorError(f"Patent not found: {patent_id}")
        matches = cross_reference_patent_to_jdih(self.index, patent_id=patent_id, limit=5)
        prompt_text = (
            f"Analyze patent {patent_id} ({doc.title}) for Indonesian patentability and "
            f"regulatory compliance.\n\n"
            f"Patent Payload:\n{json.dumps(doc.to_dict(), indent=2, ensure_ascii=False)}\n\n"
            f"Cross-Referenced JDIH Provisions:\n"
            f"{json.dumps([m.to_dict() for m in matches], indent=2, ensure_ascii=False)}"
        )
        return {
            "description": "IP and Indonesian JDIH compliance review context",
            "messages": [{"role": "user", "content": {"type": "text", "text": prompt_text}}],
        }

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        args = arguments or {}
        try:
            if name == "search_patents":
                hits = self.index.search_patents(
                    query=str(args.get("query", "")),
                    jurisdiction=args.get("jurisdiction"),
                    ipc_prefix=args.get("ipc_prefix"),
                    status=args.get("status"),
                    assignee=args.get("assignee"),
                    year_from=args.get("year_from"),
                    year_to=args.get("year_to"),
                    limit=int(args.get("limit", 10)),
                )
                payload = {"count": len(hits), "results": [h.to_dict() for h in hits]}
            elif name == "search_jdih_regulations":
                hits = self.index.search_regulations(
                    query=str(args.get("query", "")),
                    reg_type=args.get("reg_type"),
                    ministry_agency=args.get("ministry_agency"),
                    status=args.get("status"),
                    year_from=args.get("year_from"),
                    year_to=args.get("year_to"),
                    limit=int(args.get("limit", 10)),
                )
                payload = {"count": len(hits), "results": [h.to_dict() for h in hits]}
            elif name == "get_document":
                doc_id = str(args.get("doc_id") or "").strip()
                if not doc_id:
                    raise ConnectorError("Missing required parameter 'doc_id'.")
                doc = self.index.get_document(doc_id)
                if doc is None:
                    raise ConnectorError(f"Document not found: {doc_id}")
                payload = doc.to_dict()
            elif name == "cross_reference_compliance":
                matches = cross_reference_patent_to_jdih(
                    self.index,
                    patent_id=args.get("patent_id"),
                    description=str(args.get("description", "")),
                    ipc_classes=args.get("ipc_classes"),
                    limit=int(args.get("limit", 5)),
                )
                payload = {"count": len(matches), "matches": [m.to_dict() for m in matches]}
            elif name == "ingest_documents":
                records = args.get("records")
                if not isinstance(records, list):
                    raise ConnectorError("'records' must be a JSON array.")
                summary = ingest_records(self.index, records)
                if self.db_path is not None:
                    self.index.save_sqlite(self.db_path)
                payload = {"ingested": summary, "stats": self.index.stats()}
            else:
                raise ConnectorError(f"Unknown tool: {name}")

            return {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(payload, indent=2, ensure_ascii=False),
                    }
                ],
                "structuredContent": payload,
                "isError": False,
            }
        except (ConnectorError, TypeError, ValueError) as exc:
            return {
                "content": [{"type": "text", "text": f"Error: {exc}"}],
                "isError": True,
            }

    def handle_request(self, request: dict[str, Any]) -> dict[str, Any] | None:
        """Process a single JSON-RPC 2.0 request dict and return a response (or None for notifications)."""
        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params") or {}

        if not isinstance(method, str):
            return self._error_response(req_id, -32600, "Invalid Request: missing 'method'.")

        if method == "notifications/initialized":
            return None

        try:
            if method == "initialize":
                result: dict[str, Any] = {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {
                        "tools": {"listChanged": False},
                        "resources": {"subscribe": False, "listChanged": False},
                        "prompts": {"listChanged": False},
                    },
                    "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": self.tool_definitions()}
            elif method == "tools/call":
                tool_name = params.get("name")
                if not isinstance(tool_name, str):
                    return self._error_response(req_id, -32602, "Invalid params: 'name' is required.")
                result = self.call_tool(tool_name, params.get("arguments"))
            elif method == "resources/list":
                result = {"resources": self.list_resources()}
            elif method == "resources/read":
                uri = params.get("uri")
                if not isinstance(uri, str):
                    return self._error_response(req_id, -32602, "Invalid params: 'uri' is required.")
                result = self.read_resource(uri)
            elif method == "prompts/list":
                result = {"prompts": self.list_prompts()}
            elif method == "prompts/get":
                prompt_name = params.get("name")
                if not isinstance(prompt_name, str):
                    return self._error_response(req_id, -32602, "Invalid params: 'name' is required.")
                result = self.get_prompt(prompt_name, params.get("arguments"))
            else:
                return self._error_response(req_id, -32601, f"Method not found: {method}")
        except ConnectorError as exc:
            return self._error_response(req_id, -32602, str(exc))

        if req_id is None:
            return None
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    @staticmethod
    def _error_response(req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    def serve_streams(self, stdin: TextIO | None = None, stdout: TextIO | None = None) -> None:
        """Run a newline-delimited JSON-RPC stdio loop."""
        in_stream = stdin or sys.stdin
        out_stream = stdout or sys.stdout
        for raw_line in in_stream:
            line = raw_line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
            except json.JSONDecodeError as exc:
                resp = self._error_response(None, -32700, f"Parse error: {exc}")
                out_stream.write(json.dumps(resp, ensure_ascii=False) + "\n")
                out_stream.flush()
                continue

            if not isinstance(req, dict):
                resp = self._error_response(None, -32600, "Invalid Request: expected JSON object.")
            else:
                resp = self.handle_request(req)

            if resp is not None:
                out_stream.write(json.dumps(resp, ensure_ascii=False) + "\n")
                out_stream.flush()
