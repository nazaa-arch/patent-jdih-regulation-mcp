"""Connectors for normalizing, ingesting, and cross-referencing patent & JDIH records."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .index import PatentJdihIndex, tokenize
from .models import CrossReferenceMatch, JdihRegulation, PatentDisclosure
from .sample_data import get_sample_patents, get_sample_regulations


class ConnectorError(ValueError):
    """Raised when an external patent or JDIH payload fails validation."""


def normalize_patent_record(raw: dict[str, Any]) -> PatentDisclosure:
    """Validate and normalize a raw patent payload into PatentDisclosure."""
    if not isinstance(raw, dict):
        raise ConnectorError("Patent record must be a JSON object.")
    pub_num = str(raw.get("publication_number") or raw.get("doc_id") or "").strip()
    title = str(raw.get("title") or "").strip()
    if not pub_num or not title:
        raise ConnectorError("Patent record requires 'publication_number' (or 'doc_id') and 'title'.")
    doc_id = str(raw.get("doc_id") or f"PAT-{pub_num}").strip()
    normalized = dict(raw)
    normalized["doc_id"] = doc_id
    normalized["publication_number"] = pub_num
    normalized["title"] = title
    return PatentDisclosure.from_dict(normalized)


def normalize_jdih_record(raw: dict[str, Any]) -> JdihRegulation:
    """Validate and normalize a raw Indonesian JDIH regulation payload."""
    if not isinstance(raw, dict):
        raise ConnectorError("JDIH regulation record must be a JSON object.")
    reg_type = str(raw.get("reg_type") or "").strip()
    reg_number = str(raw.get("reg_number") or "").strip()
    title = str(raw.get("title") or "").strip()
    if not reg_type or not reg_number or not title or "year" not in raw:
        raise ConnectorError(
            "JDIH record requires 'reg_type', 'reg_number', 'year', and 'title'."
        )
    try:
        year = int(raw["year"])
    except (TypeError, ValueError) as exc:
        raise ConnectorError(f"Invalid JDIH regulation year: {raw.get('year')!r}") from exc

    default_id = f"JDIH-{reg_type.upper().replace(' ', '-')}-{reg_number}-{year}"
    doc_id = str(raw.get("doc_id") or default_id).strip()
    normalized = dict(raw)
    normalized["doc_id"] = doc_id
    normalized["year"] = year
    return JdihRegulation.from_dict(normalized)


def ingest_records(index: PatentJdihIndex, records: list[dict[str, Any]]) -> dict[str, int]:
    """Ingest a mixed list of patent and JDIH JSON records into an index."""
    patents_added = 0
    regulations_added = 0
    for rec in records:
        if not isinstance(rec, dict):
            raise ConnectorError("Each record must be a JSON object.")
        doc_type = str(rec.get("doc_type") or "").strip().lower()
        if doc_type == "patent" or ("publication_number" in rec and "reg_type" not in rec):
            index.add_patent(normalize_patent_record(rec))
            patents_added += 1
        elif doc_type == "jdih" or ("reg_type" in rec and "reg_number" in rec):
            index.add_regulation(normalize_jdih_record(rec))
            regulations_added += 1
        else:
            raise ConnectorError(
                "Unable to infer document type; specify 'doc_type' as 'patent' or 'jdih'."
            )
    return {"patents_added": patents_added, "regulations_added": regulations_added}


def load_documents_from_file(index: PatentJdihIndex, file_path: str | Path) -> dict[str, int]:
    """Load patent and JDIH records from a JSON array/object or NDJSON file."""
    path = Path(file_path)
    if not path.exists():
        raise ConnectorError(f"Input file not found: {path}")
    raw_text = path.read_text(encoding="utf-8").strip()
    if not raw_text:
        return {"patents_added": 0, "regulations_added": 0}

    records: list[dict[str, Any]]
    if path.suffix.lower() == ".ndjson" or ("\n" in raw_text and not raw_text.lstrip().startswith(("[", "{"))):
        records = [json.loads(line) for line in raw_text.splitlines() if line.strip()]
    else:
        parsed = json.loads(raw_text)
        if isinstance(parsed, list):
            records = parsed
        elif isinstance(parsed, dict):
            if "patents" in parsed or "regulations" in parsed:
                records = []
                for p in parsed.get("patents", []):
                    item = dict(p)
                    item.setdefault("doc_type", "patent")
                    records.append(item)
                for r in parsed.get("regulations", []):
                    item = dict(r)
                    item.setdefault("doc_type", "jdih")
                    records.append(item)
            else:
                records = [parsed]
        else:
            raise ConnectorError("JSON input must be an object, list, or {patents, regulations} bundle.")

    return ingest_records(index, records)


def build_default_index(db_path: str | Path | None = None) -> PatentJdihIndex:
    """Build an index from a SQLite store if present, or seed with the sample corpus."""
    if db_path is not None and Path(db_path).exists():
        return PatentJdihIndex.load_sqlite(db_path)

    index = PatentJdihIndex()
    index.add_many(patents=get_sample_patents(), regulations=get_sample_regulations())
    if db_path is not None:
        index.save_sqlite(db_path)
    return index


# Domain rules mapping IPC prefixes / technical concepts to Indonesian regulatory checks.
_COMPLIANCE_RULES: list[tuple[tuple[str, ...], tuple[str, ...], str]] = [
    (
        ("G06", "H04L"),
        ("software", "artificial intelligence", "algoritma", "program komputer", "federated", "ai"),
        "Computer-implemented / AI inventions require technical effect demonstration (UU Paten Pasal 4) and data governance checks (UU PDP).",
    ),
    (
        ("A61K", "A61P", "C08", "C12"),
        ("genetic", "sumber daya genetik", "herbal", "mangrove", "biopolymer", "traditional", "temulawak", "kelor"),
        "Biological or traditional-knowledge inventions must disclose genetic resource origin under UU Paten Pasal 26.",
    ),
    (
        ("H02J", "H02M"),
        ("inverter", "microgrid", "solar", "plts", "renewable energy"),
        "Grid-connected solar/inverter technologies interact with Indonesian grid-interconnection standards (Permen ESDM).",
    ),
    (
        ("G06Q", "H04L"),
        ("fintech", "transaksi", "nasabah", "data pribadi", "privacy", "privasi"),
        "Financial & personal-data processing inventions are subject to UU Pelindungan Data Pribadi (DPIA & lawful processing).",
    ),
]


def cross_reference_patent_to_jdih(
    index: PatentJdihIndex,
    *,
    patent_id: str | None = None,
    description: str = "",
    ipc_classes: list[str] | None = None,
    limit: int = 5,
) -> list[CrossReferenceMatch]:
    """Cross-reference a patent disclosure or technical summary against JDIH provisions."""
    pat: PatentDisclosure | None = None
    if patent_id:
        doc = index.get_document(patent_id)
        if not isinstance(doc, PatentDisclosure):
            raise ConnectorError(f"Patent document not found: {patent_id}")
        pat = doc

    effective_ipcs = [c.upper() for c in (ipc_classes or (pat.ipc_classes if pat else []))]
    combined_text = " ".join(
        filter(
            None,
            [
                description,
                pat.title if pat else "",
                pat.abstract if pat else "",
                " ".join(pat.claims) if pat else "",
                " ".join(pat.technical_domains) if pat else "",
                pat.legal_notes if pat else "",
                " ".join(effective_ipcs),
            ],
        )
    )
    query_tokens = set(tokenize(combined_text))
    if not query_tokens and not effective_ipcs:
        raise ConnectorError("Provide either 'patent_id' or a non-empty 'description' / 'ipc_classes'.")

    active_rationales: list[tuple[str, set[str]]] = []
    lower_blob = combined_text.lower()
    for ipc_prefixes, terms, rationale in _COMPLIANCE_RULES:
        ipc_hit = any(ipc.startswith(prefix) for ipc in effective_ipcs for prefix in ipc_prefixes)
        term_hit = any(t in lower_blob for t in terms)
        if ipc_hit or term_hit:
            active_rationales.append((rationale, set(terms)))

    matches: list[CrossReferenceMatch] = []
    for reg in index.list_regulations():
        reg_tokens = set(tokenize(f"{reg.title} {reg.summary} {' '.join(reg.subjects)}"))
        for article in reg.articles:
            art_tokens = set(tokenize(f"{article.heading} {article.text} {' '.join(article.keywords)}"))
            overlap = query_tokens & (art_tokens | reg_tokens)
            score = float(len(overlap))

            matched_rationale = ""
            for rationale, rule_terms in active_rationales:
                art_blob = f"{article.heading} {article.text} {' '.join(article.keywords)} {reg.title}".lower()
                if any(rt in art_blob for rt in rule_terms):
                    score += 3.0
                    matched_rationale = rationale
                    break

            if pat and pat.jurisdiction == "ID" and reg.reg_type == "UU" and "Paten" in reg.title:
                score += 1.5

            if score >= 2.0:
                if not matched_rationale:
                    matched_rationale = (
                        f"Matched {len(overlap)} legal/technical concepts: "
                        f"{', '.join(sorted(overlap)[:5])}."
                    )
                matches.append(
                    CrossReferenceMatch(
                        regulation_id=reg.doc_id,
                        regulation_title=reg.title,
                        reg_type=reg.reg_type,
                        status=reg.status,
                        article_number=article.article_number,
                        article_excerpt=article.text,
                        relevance_score=round(score, 2),
                        rationale=matched_rationale,
                        source_url=reg.source_url,
                    )
                )

    matches.sort(key=lambda m: (-m.relevance_score, m.regulation_id, m.article_number))
    return matches[: max(1, limit)]
