"""Typed domain models for patent disclosures, JDIH regulations, and search results."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class PatentDisclosure:
    """Structured patent disclosure record (DJKI / WIPO / USPTO style)."""

    doc_id: str
    publication_number: str
    title: str
    abstract: str
    jurisdiction: str  # e.g., "ID", "WO", "US", "EP"
    filing_date: str  # ISO YYYY-MM-DD
    publication_date: str  # ISO YYYY-MM-DD
    status: str  # e.g., "Granted", "Published", "Pending", "Expired"
    assignees: list[str] = field(default_factory=list)
    inventors: list[str] = field(default_factory=list)
    ipc_classes: list[str] = field(default_factory=list)
    claims: list[str] = field(default_factory=list)
    technical_domains: list[str] = field(default_factory=list)
    source_url: str = ""
    legal_notes: str = ""

    @property
    def filing_year(self) -> int | None:
        if len(self.filing_date) >= 4 and self.filing_date[:4].isdigit():
            return int(self.filing_date[:4])
        return None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["doc_type"] = "patent"
        return data

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> PatentDisclosure:
        return cls(
            doc_id=str(raw["doc_id"]),
            publication_number=str(raw.get("publication_number") or raw["doc_id"]),
            title=str(raw["title"]),
            abstract=str(raw.get("abstract", "")),
            jurisdiction=str(raw.get("jurisdiction", "ID")).upper(),
            filing_date=str(raw.get("filing_date", "")),
            publication_date=str(raw.get("publication_date", "")),
            status=str(raw.get("status", "Published")),
            assignees=[str(x) for x in raw.get("assignees", [])],
            inventors=[str(x) for x in raw.get("inventors", [])],
            ipc_classes=[str(x).upper() for x in raw.get("ipc_classes", [])],
            claims=[str(x) for x in raw.get("claims", [])],
            technical_domains=[str(x) for x in raw.get("technical_domains", [])],
            source_url=str(raw.get("source_url", "")),
            legal_notes=str(raw.get("legal_notes", "")),
        )


@dataclass(slots=True)
class JdihArticle:
    """Single statutory article (Pasal) within an Indonesian JDIH regulation."""

    article_number: str  # e.g., "Pasal 9", "Pasal 20"
    heading: str
    text: str
    keywords: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> JdihArticle:
        return cls(
            article_number=str(raw["article_number"]),
            heading=str(raw.get("heading", "")),
            text=str(raw["text"]),
            keywords=[str(x) for x in raw.get("keywords", [])],
        )


@dataclass(slots=True)
class JdihRegulation:
    """Structured Indonesian JDIH legal/regulatory document."""

    doc_id: str
    reg_type: str  # e.g., "UU", "PP", "Perpres", "Permen", "Peraturan DJKI"
    reg_number: str
    year: int
    title: str
    ministry_agency: str
    status: str  # e.g., "Berlaku", "Diubah Sebagian", "Dicabut"
    enacted_date: str  # ISO YYYY-MM-DD
    summary: str
    subjects: list[str] = field(default_factory=list)
    articles: list[JdihArticle] = field(default_factory=list)
    related_regulations: list[str] = field(default_factory=list)
    source_url: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["doc_type"] = "jdih"
        return data

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> JdihRegulation:
        articles = [
            a if isinstance(a, JdihArticle) else JdihArticle.from_dict(a)
            for a in raw.get("articles", [])
        ]
        return cls(
            doc_id=str(raw["doc_id"]),
            reg_type=str(raw["reg_type"]),
            reg_number=str(raw["reg_number"]),
            year=int(raw["year"]),
            title=str(raw["title"]),
            ministry_agency=str(raw.get("ministry_agency", "")),
            status=str(raw.get("status", "Berlaku")),
            enacted_date=str(raw.get("enacted_date", "")),
            summary=str(raw.get("summary", "")),
            subjects=[str(x) for x in raw.get("subjects", [])],
            articles=articles,
            related_regulations=[str(x) for x in raw.get("related_regulations", [])],
            source_url=str(raw.get("source_url", "")),
        )


@dataclass(slots=True)
class SearchResult:
    """Ranked search hit returned by the connector index."""

    doc_id: str
    doc_type: str  # "patent" | "jdih"
    title: str
    score: float
    snippet: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class CrossReferenceMatch:
    """Link between a patent disclosure and an applicable JDIH provision."""

    regulation_id: str
    regulation_title: str
    reg_type: str
    status: str
    article_number: str
    article_excerpt: str
    relevance_score: float
    rationale: str
    source_url: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
