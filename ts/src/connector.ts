import type {
  CrossReferenceMatch,
  JdihRegulation,
  PatentDisclosure,
  SearchResult,
} from "./types.js";

function tokenize(text: string): string[] {
  return (text.toLowerCase().match(/[a-z0-9]+(?:\/[a-z0-9]+)*/g) ?? []).flatMap((tok) =>
    tok.includes("/") ? [tok, ...tok.split("/").filter(Boolean)] : [tok]
  );
}

export class PatentJdihConnector {
  private patents = new Map<string, PatentDisclosure>();
  private regulations = new Map<string, JdihRegulation>();

  constructor(seed?: { patents?: PatentDisclosure[]; regulations?: JdihRegulation[] }) {
    for (const pat of seed?.patents ?? []) {
      this.patents.set(pat.doc_id, pat);
    }
    for (const reg of seed?.regulations ?? []) {
      this.regulations.set(reg.doc_id, reg);
    }
  }

  getDocument(docId: string): PatentDisclosure | JdihRegulation | undefined {
    return this.patents.get(docId) ?? this.regulations.get(docId);
  }

  searchPatents(params: {
    query?: string;
    jurisdiction?: string;
    ipc_prefix?: string;
    status?: string;
    limit?: number;
  }): SearchResult[] {
    const qTokens = new Set(tokenize(params.query ?? ""));
    const results: SearchResult[] = [];

    for (const pat of this.patents.values()) {
      if (params.jurisdiction && pat.jurisdiction.toUpperCase() !== params.jurisdiction.toUpperCase()) {
        continue;
      }
      if (params.status && pat.status.toLowerCase() !== params.status.toLowerCase()) {
        continue;
      }
      if (
        params.ipc_prefix &&
        !pat.ipc_classes.some((c) => c.toUpperCase().startsWith(params.ipc_prefix!.toUpperCase()))
      ) {
        continue;
      }

      const docTokens = new Set(
        tokenize(
          `${pat.publication_number} ${pat.title} ${pat.abstract} ${pat.ipc_classes.join(" ")} ${pat.technical_domains.join(" ")}`
        )
      );
      let score = qTokens.size === 0 ? 1 : 0;
      for (const tok of qTokens) {
        if (docTokens.has(tok)) score += 1;
      }
      if (qTokens.size > 0 && score === 0) continue;

      results.push({
        doc_id: pat.doc_id,
        doc_type: "patent",
        title: pat.title,
        score,
        snippet: pat.abstract.slice(0, 220),
        metadata: {
          publication_number: pat.publication_number,
          jurisdiction: pat.jurisdiction,
          status: pat.status,
          ipc_classes: pat.ipc_classes,
        },
      });
    }

    return results.sort((a, b) => b.score - a.score).slice(0, params.limit ?? 10);
  }

  searchRegulations(params: {
    query?: string;
    reg_type?: string;
    status?: string;
    limit?: number;
  }): SearchResult[] {
    const qTokens = new Set(tokenize(params.query ?? ""));
    const results: SearchResult[] = [];

    for (const reg of this.regulations.values()) {
      if (params.reg_type && reg.reg_type.toLowerCase() !== params.reg_type.toLowerCase()) {
        continue;
      }
      if (params.status && reg.status.toLowerCase() !== params.status.toLowerCase()) {
        continue;
      }

      const articleBlob = reg.articles
        .map((a) => `${a.article_number} ${a.heading} ${a.text} ${a.keywords.join(" ")}`)
        .join(" ");
      const docTokens = new Set(
        tokenize(`${reg.title} ${reg.summary} ${reg.subjects.join(" ")} ${articleBlob}`)
      );

      let score = qTokens.size === 0 ? 1 : 0;
      for (const tok of qTokens) {
        if (docTokens.has(tok)) score += 1;
      }
      if (qTokens.size > 0 && score === 0) continue;

      results.push({
        doc_id: reg.doc_id,
        doc_type: "jdih",
        title: reg.title,
        score,
        snippet: reg.summary.slice(0, 220),
        metadata: {
          reg_type: reg.reg_type,
          reg_number: reg.reg_number,
          year: reg.year,
          status: reg.status,
        },
      });
    }

    return results.sort((a, b) => b.score - a.score).slice(0, params.limit ?? 10);
  }

  crossReference(params: {
    patent_id?: string;
    description?: string;
    ipc_classes?: string[];
    limit?: number;
  }): CrossReferenceMatch[] {
    const patent = params.patent_id ? this.patents.get(params.patent_id) : undefined;
    const blob = [
      params.description ?? "",
      patent?.title ?? "",
      patent?.abstract ?? "",
      ...(params.ipc_classes ?? patent?.ipc_classes ?? []),
      ...(patent?.technical_domains ?? []),
    ].join(" ");
    const qTokens = new Set(tokenize(blob));

    const matches: CrossReferenceMatch[] = [];
    for (const reg of this.regulations.values()) {
      for (const article of reg.articles) {
        const artTokens = new Set(
          tokenize(`${article.heading} ${article.text} ${article.keywords.join(" ")}`)
        );
        let overlap = 0;
        for (const tok of qTokens) {
          if (artTokens.has(tok)) overlap += 1;
        }
        if (overlap >= 2) {
          matches.push({
            regulation_id: reg.doc_id,
            regulation_title: reg.title,
            reg_type: reg.reg_type,
            status: reg.status,
            article_number: article.article_number,
            article_excerpt: article.text,
            relevance_score: overlap,
            rationale: `Matched ${overlap} overlapping technical/legal terms.`,
            source_url: reg.source_url,
          });
        }
      }
    }
    return matches.sort((a, b) => b.relevance_score - a.relevance_score).slice(0, params.limit ?? 5);
  }
}
