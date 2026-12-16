import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { PatentJdihConnector } from "./connector.js";

const connector = new PatentJdihConnector({
  patents: [
    {
      doc_id: "PAT-IDP000089412",
      doc_type: "patent",
      publication_number: "IDP000089412",
      title: "Sistem Deteksi Anomali Transaksi Keuangan Berbasis Jaringan Saraf Tiruan Terfederasi",
      abstract:
        "Federated learning fraud detection architecture keeping customer personal data localized within bank servers.",
      jurisdiction: "ID",
      filing_date: "2023-05-12",
      publication_date: "2024-11-18",
      status: "Published",
      assignees: ["PT FinTech Nusantara Tbk"],
      inventors: ["Raka Pratama"],
      ipc_classes: ["G06N3/08", "G06Q20/40"],
      claims: ["1. Encrypted federated gradient aggregation system for payment anomaly detection."],
      technical_domains: ["artificial intelligence", "fintech", "data privacy", "software"],
      source_url: "https://pdki-indonesia.dgip.go.id/detail/IDP000089412",
      legal_notes: "Check Pasal 4 UU Paten technical effect requirement.",
    },
  ],
  regulations: [
    {
      doc_id: "JDIH-UU-13-2016",
      doc_type: "jdih",
      reg_type: "UU",
      reg_number: "13",
      year: 2016,
      title: "Undang-Undang Nomor 13 Tahun 2016 tentang Paten",
      ministry_agency: "Kementerian Hukum dan HAM (DJKI)",
      status: "Diubah Sebagian",
      enacted_date: "2016-08-26",
      summary: "Primary Indonesian Patent Law regulating patentability, software exclusions, and genetic resource disclosure.",
      subjects: ["paten", "software", "sumber daya genetik"],
      articles: [
        {
          article_number: "Pasal 4",
          heading: "Program Komputer & Efek Teknis",
          text: "Invensi tidak mencakup aturan dan metode yang hanya berisi program komputer tanpa efek teknis.",
          keywords: ["program komputer", "software", "artificial intelligence"],
        },
      ],
      related_regulations: ["JDIH-UU-65-2024"],
      source_url: "https://peraturan.bpk.go.id/Details/37538/uu-no-13-tahun-2016",
    },
  ],
});

const server = new McpServer({
  name: "patent-jdih-regulation-mcp-ts",
  version: "0.1.0",
});

server.tool(
  "search_patents",
  "Search indexed patent disclosures by query, jurisdiction, IPC prefix, or status.",
  {
    query: z.string().optional(),
    jurisdiction: z.string().optional(),
    ipc_prefix: z.string().optional(),
    status: z.string().optional(),
    limit: z.number().int().min(1).max(50).optional(),
  },
  async (args) => ({
    content: [{ type: "text", text: JSON.stringify(connector.searchPatents(args), null, 2) }],
  })
);

server.tool(
  "search_jdih_regulations",
  "Search Indonesian JDIH regulations by keywords, regulation type, or status.",
  {
    query: z.string().optional(),
    reg_type: z.string().optional(),
    status: z.string().optional(),
    limit: z.number().int().min(1).max(50).optional(),
  },
  async (args) => ({
    content: [{ type: "text", text: JSON.stringify(connector.searchRegulations(args), null, 2) }],
  })
);

server.tool(
  "get_document",
  "Retrieve full patent or JDIH regulation record by doc_id.",
  { doc_id: z.string() },
  async ({ doc_id }) => {
    const doc = connector.getDocument(doc_id);
    if (!doc) {
      return { isError: true, content: [{ type: "text", text: `Document not found: ${doc_id}` }] };
    }
    return { content: [{ type: "text", text: JSON.stringify(doc, null, 2) }] };
  }
);

server.tool(
  "cross_reference_compliance",
  "Cross-reference a patent disclosure or technical summary against Indonesian JDIH regulations.",
  {
    patent_id: z.string().optional(),
    description: z.string().optional(),
    ipc_classes: z.array(z.string()).optional(),
    limit: z.number().int().min(1).max(20).optional(),
  },
  async (args) => ({
    content: [{ type: "text", text: JSON.stringify(connector.crossReference(args), null, 2) }],
  })
);

async function main(): Promise<void> {
  const transport = new StdioServerTransport();
  await server.connect(transport);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
