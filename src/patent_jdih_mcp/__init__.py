"""Patent & JDIH Regulation MCP Connector.

Indexes patent disclosures (DJKI/WIPO/USPTO) and Indonesian JDIH regulations
for structured AI assistant queries over Model Context Protocol (MCP).
"""

from .connectors import (
    ConnectorError,
    build_default_index,
    cross_reference_patent_to_jdih,
    load_documents_from_file,
    normalize_jdih_record,
    normalize_patent_record,
)
from .index import PatentJdihIndex
from .mcp_server import MCPServer
from .models import (
    CrossReferenceMatch,
    JdihArticle,
    JdihRegulation,
    PatentDisclosure,
    SearchResult,
)

__all__ = [
    "ConnectorError",
    "CrossReferenceMatch",
    "JdihArticle",
    "JdihRegulation",
    "MCPServer",
    "PatentDisclosure",
    "PatentJdihIndex",
    "SearchResult",
    "build_default_index",
    "cross_reference_patent_to_jdih",
    "load_documents_from_file",
    "normalize_jdih_record",
    "normalize_patent_record",
]

__version__ = "0.1.0"
