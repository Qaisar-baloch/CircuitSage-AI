"""Evidence records preserve source identity and page-level provenance."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class SourceDocument:
    document_id: str
    title: str
    model: str | None
    revision: str | None
    url: str | None
    sha256: str
    source_type: str
    rights: str
    fetched_at: datetime


@dataclass(frozen=True)
class EvidenceChunk:
    chunk_id: str
    document: SourceDocument
    page: int
    section: str | None
    text: str

    @property
    def citation(self) -> str:
        model = f"; model {self.document.model}" if self.document.model else ""
        revision = f"; revision {self.document.revision}" if self.document.revision else ""
        link = f"; {self.document.url}" if self.document.url else ""
        return f"{self.document.title}, p. {self.page}{model}{revision}{link}"


@dataclass(frozen=True)
class RetrievalResult:
    chunks: tuple[EvidenceChunk, ...]
    mode: str
    warnings: tuple[str, ...] = ()
