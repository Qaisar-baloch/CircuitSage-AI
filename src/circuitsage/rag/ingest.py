"""PDF and text ingestion with explicit page metadata and bounded inputs."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from uuid import uuid4

from circuitsage.rag.models import EvidenceChunk, SourceDocument

MAX_PDF_BYTES = 15 * 1024 * 1024
MAX_PDF_PAGES = 100


def split_text(text: str, *, chunk_size: int = 550, overlap: int = 90) -> list[str]:
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("chunk_size must be positive and overlap must be smaller than chunk_size")
    words = text.split()
    chunks: list[str] = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - overlap
    return chunks


def ingest_text(
    text: str,
    *,
    title: str,
    model: str | None = None,
    revision: str | None = None,
    url: str | None = None,
    source_type: str = "user_upload",
    rights: str = "user-provided; not independently verified",
) -> tuple[SourceDocument, tuple[EvidenceChunk, ...]]:
    if not text.strip():
        raise ValueError("document contains no extractable text")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    document = SourceDocument(
        document_id=str(uuid4()), title=title, model=model, revision=revision, url=url,
        sha256=digest, source_type=source_type, rights=rights,
        fetched_at=datetime.now(timezone.utc),
    )
    chunks = tuple(
        EvidenceChunk(str(uuid4()), document, page, None, chunk)
        for page, page_text in enumerate(text.split("\f"), start=1)
        for chunk in split_text(page_text, chunk_size=135, overlap=30)
    )
    return document, chunks


def ingest_pdf(
    content: bytes,
    *,
    title: str,
    model: str | None = None,
    revision: str | None = None,
    url: str | None = None,
    rights: str = "user-provided; redistribution permission not verified",
) -> tuple[SourceDocument, tuple[EvidenceChunk, ...], tuple[str, ...]]:
    if len(content) > MAX_PDF_BYTES:
        raise ValueError("PDF exceeds the 15 MB upload limit")
    if not content.startswith(b"%PDF-"):
        raise ValueError("file does not have a PDF signature")
    try:
        import fitz  # PyMuPDF, installed by the optional rag extra
    except ImportError as exc:
        raise RuntimeError("PDF ingestion requires the optional 'rag' dependencies") from exc

    warnings: list[str] = []
    pages: list[str] = []
    try:
        with fitz.open(stream=content, filetype="pdf") as pdf:
            if pdf.is_encrypted:
                raise ValueError("encrypted PDFs are not supported")
            if len(pdf) > MAX_PDF_PAGES:
                raise ValueError("PDF exceeds the 100 page limit")
            for page in pdf:
                text = page.get_text("text")
                if not text.strip():
                    warnings.append(f"page_{page.number + 1}_has_no_extractable_text")
                pages.append(text)
    except fitz.FileDataError as exc:
        raise ValueError("file is not a readable PDF") from exc
    document, chunks = ingest_text(
        "\f".join(pages), title=title, model=model, revision=revision, url=url,
        source_type="pdf_upload", rights=rights,
    )
    # Hash the original file bytes, not its extracted text.
    import dataclasses
    document = dataclasses.replace(document, sha256=hashlib.sha256(content).hexdigest())
    chunks = tuple(dataclasses.replace(chunk, document=document) for chunk in chunks)
    if not chunks:
        raise ValueError("PDF contains no extractable text")
    return document, chunks, tuple(warnings)
