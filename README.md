# Patent & JDIH Regulation MCP Connector

[![CI](https://github.com/nazaa-arch/patent-jdih-regulation-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/nazaa-arch/patent-jdih-regulation-mcp/actions/workflows/ci.yml) ![Update](https://img.shields.io/badge/label-update%20%7C%202026--12--19-2ea44f) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

**Patent & JDIH Regulation MCP Connector** (`patent-jdih-regulation-mcp`) is an open-source Model Context Protocol (MCP) connector that indexes patent disclosures (DJKI, WIPO, USPTO) alongside Indonesian legal regulations from **JDIH** (*Jaringan Dokumentasi dan Informasi Hukum*) for structured AI assistant queries.

Inspired by enterprise IP connector patterns (such as Clarivate's IPOne MCP connector for legal AI workflows), this repository bridges technical patent intelligence (claims, IPC codes, assignees, legal status) with Indonesian statutory compliance (UU Paten, UU PDP, Permen, PP) in a single structured MCP server.

---

## Key Features

- **Unified Bilingual Search Index (BM25 + Metadata Filters)**
  - Indexes both patent disclosures (Indonesian & English) and Indonesian JDIH regulations down to the article (*Pasal*) level.
  - Supports structured filtering by `jurisdiction`, `ipc_prefix`, `assignee`, `year_from`/`year_to`, `reg_type` (`UU`, `PP`, `Perpres`, `Permen`), `ministry_agency`, and `status` (`Berlaku`, `Diubah Sebagian`, `Dicabut`, `Granted`, `Published`).
- **Patent-to-JDIH Compliance Cross-Referencing**
  - Automatically links patent IPC classes and technical claims to applicable Indonesian statutory requirements (e.g., computer-implemented invention technical effect under **UU No. 13/2016 jo. UU No. 65/2024 Pasal 4**, genetic resource origin disclosure under **Pasal 26**, personal data DPIA under **UU No. 27/2022 Pasal 34**, and grid-interconnection rules under **Permen ESDM**).
- **Zero-Dependency Python MCP Server & CLI**
  - Implements MCP JSON-RPC 2.0 over `stdio` (`initialize`, `tools/list`, `tools/call`, `resources/list`, `resources/read`, `prompts/list`, `prompts/get`) using **Python standard library only**.
  - Optional SQLite persistence (`--db`) for custom ingested JSON/NDJSON corpora.
- **TypeScript MCP Starter Included**
  - Includes a mirrored TypeScript MCP server starter under [`ts/`](ts/) using `@modelcontextprotocol/sdk` and `zod`.

---

## Architecture

```text
patent-jdih-regulation-mcp/
├── cli.py                        # Zero-setup CLI wrapper (`python cli.py ...`)
├── pyproject.toml                # Python package metadata (zero runtime dependencies)
├── data/
│   └── sample_bundle.json        # Example JSON bundle for `ingest`
├── src/patent_jdih_mcp/
│   ├── models.py                 # PatentDisclosure, JdihRegulation, JdihArticle, SearchResult
│   ├── sample_data.py            # Offline-ready DJKI/WIPO/USPTO + Indonesian JDIH seed corpus
│   ├── index.py                  # Field-weighted BM25 inverted index + SQLite store
│   ├── connectors.py             # Normalizers, JSON/NDJSON ingestor, JDIH cross-reference engine
│   ├── mcp_server.py             # MCP JSON-RPC 2.0 stdio server (tools, resources, prompts)
│   └── cli.py                    # CLI subcommands (serve, search, inspect, cross-ref, ingest, stats)
├── ts/                           # TypeScript MCP starter mirroring the Python connector
│   ├── package.json
│   ├── tsconfig.json
│   └── src/
│       ├── types.ts
│       ├── connector.ts
│       └── server.ts
└── tests/                        # Python unittest suite
    ├── test_index.py
    ├── test_connectors.py
    └── test_mcp_server.py
```

### Exposed MCP Tools

| Tool | Purpose |
| :--- | :--- |
| `search_patents` | Query patent disclosures with `jurisdiction`, `ipc_prefix`, `status`, `assignee`, and year filters |
| `search_jdih_regulations` | Query JDIH regulations with `reg_type`, `ministry_agency`, `status`, and year filters |
| `get_document` | Retrieve full structured patent disclosure (claims, IPCs) or JDIH regulation (`Pasal` articles) |
| `cross_reference_compliance` | Map a `patent_id` or invention description + IPC codes to relevant Indonesian JDIH provisions |
| `ingest_documents` | Validate and index new patent or JDIH JSON records at runtime |

---

## Installation & Quick Start

### Python (Zero External Dependencies)

Requires **Python 3.10+**. No `pip install` is required to run the CLI, MCP server, or test suite:

```bash
# Run index statistics
python cli.py stats

# Search patents in Indonesian jurisdiction
python cli.py search "federated" --kind patent --jurisdiction ID

# Search JDIH regulations by type
python cli.py search "program komputer" --kind jdih --reg-type UU

# Inspect a full document with articles or claims
python cli.py inspect JDIH-UU-13-2016

# Cross-reference a patent against Indonesian JDIH rules
python cli.py cross-ref --patent-id PAT-IDP000089412

# Ingest an external JSON/NDJSON bundle into a persistent SQLite store
python cli.py --db ./connector.db ingest data/sample_bundle.json

# Start the MCP stdio server (for Claude Desktop, Cursor, Antigravity, etc.)
python cli.py --db ./connector.db serve
```

Or install in editable mode:

```bash
pip install -e .
patent-jdih-mcp serve
```

### Example MCP Client Configuration

```json
{
  "mcpServers": {
    "patent-jdih": {
      "command": "python",
      "args": [
        "/path/to/patent-jdih-regulation-mcp/cli.py",
        "serve"
      ]
    }
  }
}
```

### TypeScript MCP Starter

```bash
cd ts
npm install
npm run build
npm start
```

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```

---

## License

MIT License — Copyright (c) 2026 Muhammad Naza Firmansyah. See [LICENSE](LICENSE).
