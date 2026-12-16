export interface PatentDisclosure {
  doc_id: string;
  doc_type: "patent";
  publication_number: string;
  title: string;
  abstract: string;
  jurisdiction: string;
  filing_date: string;
  publication_date: string;
  status: string;
  assignees: string[];
  inventors: string[];
  ipc_classes: string[];
  claims: string[];
  technical_domains: string[];
  source_url: string;
  legal_notes: string;
}

export interface JdihArticle {
  article_number: string;
  heading: string;
  text: string;
  keywords: string[];
}

export interface JdihRegulation {
  doc_id: string;
  doc_type: "jdih";
  reg_type: string;
  reg_number: string;
  year: number;
  title: string;
  ministry_agency: string;
  status: string;
  enacted_date: string;
  summary: string;
  subjects: string[];
  articles: JdihArticle[];
  related_regulations: string[];
  source_url: string;
}

export interface SearchResult {
  doc_id: string;
  doc_type: "patent" | "jdih";
  title: string;
  score: number;
  snippet: string;
  metadata: Record<string, unknown>;
}

export interface CrossReferenceMatch {
  regulation_id: string;
  regulation_title: string;
  reg_type: string;
  status: string;
  article_number: string;
  article_excerpt: string;
  relevance_score: number;
  rationale: string;
  source_url: string;
}
