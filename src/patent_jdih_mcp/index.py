"""In-memory and SQLite-backed search index for patents and JDIH regulations."""

from __future__ import annotations

import json
import math
import re
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from typing import Any

from .models import JdihRegulation, PatentDisclosure, SearchResult

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:/[a-z0-9]+)*", re.IGNORECASE)


def tokenize(text: str) -> list[str]:
    """Tokenize bilingual (Indonesian/English) legal and technical text."""
    if not text:
        return []
    tokens: list[str] = []
    for match in _TOKEN_RE.findall(text.lower()):
        tokens.append(match)
        if "/" in match:
            # Also index IPC prefix/subcomponents (e.g. G06N3/08 -> g06n3, 08, g06n)
            parts = match.split("/")
            tokens.extend(p for p in parts if p)
            if len(parts[0]) >= 4:
                tokens.append(parts[0][:4])
    return tokens


def _extract_snippet(text: str, query_tokens: set[str], max_len: int = 220) -> str:
    """Extract a readable snippet centered around the first query term match."""
    clean = " ".join(text.split())
    if len(clean) <= max_len:
        return clean
    lowered = clean.lower()
    pos = -1
    for tok in query_tokens:
        idx = lowered.find(tok)
        if idx != -1 and (pos == -1 or idx < pos):
            pos = idx
    if pos == -1:
        return clean[: max_len - 3].rstrip() + "..."
    start = max(0, pos - 60)
    end = min(len(clean), start + max_len)
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(clean) else ""
    return f"{prefix}{clean[start:end].strip()}{suffix}"


class PatentJdihIndex:
    """Unified BM25 + metadata filter index over patent disclosures and JDIH regulations."""

    def __init__(self) -> None:
        self._patents: dict[str, PatentDisclosure] = {}
        self._regulations: dict[str, JdihRegulation] = {}
        self._doc_fields: dict[str, dict[str, list[str]]] = {}
        self._df: Counter[str] = Counter()
        self._avg_len: float = 1.0
        self._dirty: bool = False

    def add_patent(self, patent: PatentDisclosure) -> None:
        self._patents[patent.doc_id] = patent
        self._dirty = True

    def add_regulation(self, regulation: JdihRegulation) -> None:
        self._regulations[regulation.doc_id] = regulation
        self._dirty = True

    def add_many(
        self,
        patents: list[PatentDisclosure] | None = None,
        regulations: list[JdihRegulation] | None = None,
    ) -> None:
        for pat in patents or []:
            self._patents[pat.doc_id] = pat
        for reg in regulations or []:
            self._regulations[reg.doc_id] = reg
        self._dirty = True

    def get_document(self, doc_id: str) -> PatentDisclosure | JdihRegulation | None:
        if doc_id in self._patents:
            return self._patents[doc_id]
        return self._regulations.get(doc_id)

    def list_patents(self) -> list[PatentDisclosure]:
        return list(self._patents.values())

    def list_regulations(self) -> list[JdihRegulation]:
        return list(self._regulations.values())

    def stats(self) -> dict[str, Any]:
        jurisdictions: Counter[str] = Counter(p.jurisdiction for p in self._patents.values())
        patent_statuses: Counter[str] = Counter(p.status for p in self._patents.values())
        reg_types: Counter[str] = Counter(r.reg_type for r in self._regulations.values())
        reg_statuses: Counter[str] = Counter(r.status for r in self._regulations.values())
        return {
            "total_documents": len(self._patents) + len(self._regulations),
            "patent_count": len(self._patents),
            "jdih_regulation_count": len(self._regulations),
            "patent_jurisdictions": dict(jurisdictions),
            "patent_statuses": dict(patent_statuses),
            "jdih_reg_types": dict(reg_types),
            "jdih_statuses": dict(reg_statuses),
        }

    def _rebuild_index(self) -> None:
        self._doc_fields.clear()
        self._df.clear()
        total_len = 0

        for doc_id, pat in self._patents.items():
            fields = {
                "title": tokenize(f"{pat.publication_number} {pat.title}"),
                "tags": tokenize(" ".join(pat.ipc_classes + pat.technical_domains + pat.assignees)),
                "body": tokenize(f"{pat.abstract} {' '.join(pat.claims)} {pat.legal_notes}"),
            }
            self._doc_fields[doc_id] = fields
            unique_terms = set(fields["title"] + fields["tags"] + fields["body"])
            for term in unique_terms:
                self._df[term] += 1
            total_len += sum(len(v) for v in fields.values())

        for doc_id, reg in self._regulations.items():
            article_text = " ".join(
                f"{a.article_number} {a.heading} {a.text} {' '.join(a.keywords)}"
                for a in reg.articles
            )
            fields = {
                "title": tokenize(f"{reg.reg_type} {reg.reg_number} {reg.year} {reg.title}"),
                "tags": tokenize(" ".join(reg.subjects + [reg.ministry_agency, reg.reg_type])),
                "body": tokenize(f"{reg.summary} {article_text}"),
            }
            self._doc_fields[doc_id] = fields
            unique_terms = set(fields["title"] + fields["tags"] + fields["body"])
            for term in unique_terms:
                self._df[term] += 1
            total_len += sum(len(v) for v in fields.values())

        doc_count = len(self._doc_fields)
        self._avg_len = (total_len / doc_count) if doc_count else 1.0
        self._dirty = False

    def _score_document(self, doc_id: str, query_tokens: list[str]) -> float:
        if not query_tokens:
            return 1.0
        fields = self._doc_fields.get(doc_id)
        if not fields:
            return 0.0

        weights = {"title": 3.0, "tags": 2.2, "body": 1.0}
        n_docs = max(len(self._doc_fields), 1)
        doc_len = max(sum(len(v) for v in fields.values()), 1)
        k1 = 1.5
        b = 0.75

        score = 0.0
        for term in set(query_tokens):
            df = self._df.get(term, 0)
            if df == 0:
                continue
            idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
            weighted_tf = 0.0
            for field_name, tokens in fields.items():
                tf = tokens.count(term)
                if tf:
                    weighted_tf += tf * weights[field_name]
            if weighted_tf > 0:
                denom = weighted_tf + k1 * (1.0 - b + b * (doc_len / self._avg_len))
                score += idf * ((weighted_tf * (k1 + 1.0)) / denom)
        return round(score, 4)

    def search_patents(
        self,
        query: str = "",
        *,
        jurisdiction: str | None = None,
        ipc_prefix: str | None = None,
        status: str | None = None,
        assignee: str | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        limit: int = 10,
    ) -> list[SearchResult]:
        if self._dirty:
            self._rebuild_index()

        q_tokens = tokenize(query)
        q_set = set(q_tokens)
        results: list[SearchResult] = []

        for pat in self._patents.values():
            if jurisdiction and pat.jurisdiction.upper() != jurisdiction.strip().upper():
                continue
            if status and pat.status.lower() != status.strip().lower():
                continue
            if ipc_prefix:
                prefix_upper = ipc_prefix.strip().upper()
                if not any(c.upper().startswith(prefix_upper) for c in pat.ipc_classes):
                    continue
            if assignee:
                needle = assignee.strip().lower()
                if not any(needle in a.lower() for a in pat.assignees):
                    continue
            f_year = pat.filing_year
            if year_from is not None and (f_year is None or f_year < year_from):
                continue
            if year_to is not None and (f_year is None or f_year > year_to):
                continue

            score = self._score_document(pat.doc_id, q_tokens)
            if q_tokens and score <= 0.0:
                continue

            results.append(
                SearchResult(
                    doc_id=pat.doc_id,
                    doc_type="patent",
                    title=pat.title,
                    score=score,
                    snippet=_extract_snippet(pat.abstract, q_set),
                    metadata={
                        "publication_number": pat.publication_number,
                        "jurisdiction": pat.jurisdiction,
                        "filing_date": pat.filing_date,
                        "publication_date": pat.publication_date,
                        "status": pat.status,
                        "assignees": pat.assignees,
                        "ipc_classes": pat.ipc_classes,
                        "source_url": pat.source_url,
                    },
                )
            )

        if q_tokens:
            results.sort(key=lambda r: (-r.score, r.doc_id))
        else:
            results.sort(key=lambda r: (r.metadata.get("publication_date", ""), r.doc_id), reverse=True)
        return results[: max(1, limit)]

    def search_regulations(
        self,
        query: str = "",
        *,
        reg_type: str | None = None,
        ministry_agency: str | None = None,
        status: str | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        limit: int = 10,
    ) -> list[SearchResult]:
        if self._dirty:
            self._rebuild_index()

        q_tokens = tokenize(query)
        q_set = set(q_tokens)
        results: list[SearchResult] = []

        for reg in self._regulations.values():
            if reg_type and reg.reg_type.lower() != reg_type.strip().lower():
                continue
            if status and reg.status.lower() != status.strip().lower():
                continue
            if ministry_agency and ministry_agency.strip().lower() not in reg.ministry_agency.lower():
                continue
            if year_from is not None and reg.year < year_from:
                continue
            if year_to is not None and reg.year > year_to:
                continue

            score = self._score_document(reg.doc_id, q_tokens)
            if q_tokens and score <= 0.0:
                continue

            article_blob = " ".join(f"{a.article_number}: {a.text}" for a in reg.articles)
            snippet_source = f"{reg.summary} {article_blob}".strip()
            results.append(
                SearchResult(
                    doc_id=reg.doc_id,
                    doc_type="jdih",
                    title=reg.title,
                    score=score,
                    snippet=_extract_snippet(snippet_source, q_set),
                    metadata={
                        "reg_type": reg.reg_type,
                        "reg_number": reg.reg_number,
                        "year": reg.year,
                        "ministry_agency": reg.ministry_agency,
                        "status": reg.status,
                        "enacted_date": reg.enacted_date,
                        "article_count": len(reg.articles),
                        "source_url": reg.source_url,
                    },
                )
            )

        if q_tokens:
            results.sort(key=lambda r: (-r.score, r.doc_id))
        else:
            results.sort(key=lambda r: (r.metadata.get("year", 0), r.doc_id), reverse=True)
        return results[: max(1, limit)]

    def search_all(self, query: str, limit: int = 10) -> list[SearchResult]:
        patents = self.search_patents(query=query, limit=limit)
        regs = self.search_regulations(query=query, limit=limit)
        combined = patents + regs
        if tokenize(query):
            combined.sort(key=lambda r: (-r.score, r.doc_id))
        else:
            combined.sort(key=lambda r: r.doc_id)
        return combined[: max(1, limit)]

    def save_sqlite(self, db_path: str | Path) -> None:
        """Persist all indexed patents and JDIH regulations into a SQLite database."""
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    doc_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute("DELETE FROM documents")
            rows: list[tuple[str, str, str]] = []
            for pat in self._patents.values():
                rows.append((pat.doc_id, "patent", json.dumps(pat.to_dict(), ensure_ascii=False)))
            for reg in self._regulations.values():
                rows.append((reg.doc_id, "jdih", json.dumps(reg.to_dict(), ensure_ascii=False)))
            conn.executemany(
                "INSERT INTO documents (doc_id, doc_type, payload_json) VALUES (?, ?, ?)",
                rows,
            )

    @classmethod
    def load_sqlite(cls, db_path: str | Path) -> PatentJdihIndex:
        """Load an index from a SQLite database created by save_sqlite."""
        index = cls()
        with closing(sqlite3.connect(Path(db_path))) as conn:
            cur = conn.execute("SELECT doc_type, payload_json FROM documents")
            for doc_type, payload_json in cur.fetchall():
                raw = json.loads(payload_json)
                if doc_type == "patent":
                    index.add_patent(PatentDisclosure.from_dict(raw))
                elif doc_type == "jdih":
                    index.add_regulation(JdihRegulation.from_dict(raw))
        return index
