"""Command-line interface for Patent & JDIH Regulation MCP Connector."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .connectors import (
    ConnectorError,
    build_default_index,
    cross_reference_patent_to_jdih,
    load_documents_from_file,
)
from .mcp_server import MCPServer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="patent-jdih-mcp",
        description="Index and query patent disclosures and Indonesian JDIH regulations via CLI or MCP stdio.",
    )
    parser.add_argument(
        "--db",
        type=str,
        default=None,
        help="Optional SQLite database path for persisting custom ingested records.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # serve
    sub.add_parser("serve", help="Start the MCP JSON-RPC 2.0 stdio server.")

    # search
    p_search = sub.add_parser("search", help="Search patent disclosures and/or JDIH regulations.")
    p_search.add_argument("query", nargs="?", default="", help="Search query keywords.")
    p_search.add_argument(
        "--kind",
        choices=["all", "patent", "jdih"],
        default="all",
        help="Filter by document domain.",
    )
    p_search.add_argument("--jurisdiction", default=None, help="Patent jurisdiction (e.g., ID, WO, US).")
    p_search.add_argument("--ipc", default=None, help="Patent IPC prefix (e.g., G06N, A61K).")
    p_search.add_argument("--reg-type", default=None, help="JDIH regulation type (e.g., UU, PP, Permen).")
    p_search.add_argument("--status", default=None, help="Document status filter.")
    p_search.add_argument("--limit", type=int, default=10, help="Maximum results.")
    p_search.add_argument("--json", action="store_true", help="Emit structured JSON output.")

    # inspect
    p_inspect = sub.add_parser("inspect", help="Inspect a full patent or JDIH document by doc_id.")
    p_inspect.add_argument("doc_id", help="Document ID (e.g., PAT-IDP000089412 or JDIH-UU-13-2016).")

    # cross-ref
    p_xref = sub.add_parser("cross-ref", help="Cross-reference a patent or description against JDIH rules.")
    p_xref.add_argument("--patent-id", default=None, help="Indexed patent doc_id.")
    p_xref.add_argument("--description", default="", help="Technical description text.")
    p_xref.add_argument("--ipc", nargs="*", default=None, help="Optional IPC classes.")
    p_xref.add_argument("--limit", type=int, default=5)
    p_xref.add_argument("--json", action="store_true", help="Emit structured JSON output.")

    # ingest
    p_ingest = sub.add_parser("ingest", help="Ingest external JSON or NDJSON patent/JDIH records.")
    p_ingest.add_argument("file", help="Path to JSON or NDJSON file.")

    # stats
    sub.add_parser("stats", help="Print index statistics as JSON.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    index = build_default_index(args.db)

    try:
        if args.command == "serve":
            server = MCPServer(index=index, db_path=args.db)
            server.serve_streams()
            return 0

        if args.command == "stats":
            print(json.dumps(index.stats(), indent=2, ensure_ascii=False))
            return 0

        if args.command == "inspect":
            doc = index.get_document(args.doc_id)
            if doc is None:
                print(f"Document not found: {args.doc_id}", file=sys.stderr)
                return 1
            print(json.dumps(doc.to_dict(), indent=2, ensure_ascii=False))
            return 0

        if args.command == "ingest":
            summary = load_documents_from_file(index, Path(args.file))
            if args.db:
                index.save_sqlite(args.db)
            print(json.dumps({"ingested": summary, "stats": index.stats()}, indent=2, ensure_ascii=False))
            return 0

        if args.command == "search":
            if args.kind == "patent":
                results = index.search_patents(
                    query=args.query,
                    jurisdiction=args.jurisdiction,
                    ipc_prefix=args.ipc,
                    status=args.status,
                    limit=args.limit,
                )
            elif args.kind == "jdih":
                results = index.search_regulations(
                    query=args.query,
                    reg_type=args.reg_type,
                    status=args.status,
                    limit=args.limit,
                )
            else:
                results = index.search_all(query=args.query, limit=args.limit)

            if args.json:
                print(json.dumps([r.to_dict() for r in results], indent=2, ensure_ascii=False))
            else:
                if not results:
                    print("No matching documents found.")
                for hit in results:
                    print(f"[{hit.doc_type.upper()}] {hit.doc_id} (score={hit.score}) - {hit.title}")
                    print(f"  {hit.snippet}")
            return 0

        if args.command == "cross-ref":
            matches = cross_reference_patent_to_jdih(
                index,
                patent_id=args.patent_id,
                description=args.description,
                ipc_classes=args.ipc,
                limit=args.limit,
            )
            if args.json:
                print(json.dumps([m.to_dict() for m in matches], indent=2, ensure_ascii=False))
            else:
                if not matches:
                    print("No JDIH cross-references matched.")
                for m in matches:
                    print(f"[{m.regulation_id} | {m.article_number}] score={m.relevance_score} ({m.status})")
                    print(f"  Regulation: {m.regulation_title}")
                    print(f"  Rationale : {m.rationale}")
            return 0

    except ConnectorError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
