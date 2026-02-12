"""PDF extraction service using PyMuPDF."""

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Generator
import fitz  # PyMuPDF

from app.config import settings


@dataclass
class TextBlock:
    """A block of text with metadata."""
    text: str
    page_num: int
    bbox: tuple[float, float, float, float]  # x0, y0, x1, y1
    font_size: float
    is_bold: bool = False
    is_heading: bool = False


@dataclass
class PageContent:
    """Content extracted from a page."""
    page_num: int
    text: str
    blocks: list[TextBlock] = field(default_factory=list)


@dataclass
class PDFMetadata:
    """Metadata extracted from a PDF."""
    title: Optional[str] = None
    authors: Optional[list[str]] = None
    year: Optional[int] = None
    num_pages: int = 0
    file_hash: str = ""


class PDFService:
    """Service for extracting text and metadata from PDFs."""

    # Patterns for detecting headings
    HEADING_PATTERNS = [
        re.compile(r'^(\d+\.)+\s+[A-Z]'),  # Numbered: 1.2.3 Introduction
        re.compile(r'^[A-Z][A-Z\s]{2,}$'),  # ALL CAPS
        re.compile(r'^\d+\.\s+[A-Z]'),  # Simple numbered: 1. Introduction
        re.compile(r'^(Abstract|Introduction|Methods|Results|Discussion|Conclusion|References)s?$', re.IGNORECASE),
    ]

    def __init__(self):
        self.batch_size = settings.PDF_BATCH_SIZE

    def compute_file_hash(self, file_path: str) -> str:
        """Compute SHA256 hash of a file."""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def extract_metadata(self, file_path: str) -> PDFMetadata:
        """Extract metadata from a PDF file."""
        with fitz.open(file_path) as doc:
            metadata = doc.metadata

            # Extract title
            title = metadata.get("title", "")
            if not title:
                # Try to get title from first page
                if doc.page_count > 0:
                    first_page = doc[0]
                    blocks = first_page.get_text("dict")["blocks"]
                    # Find the largest font text on first page as potential title
                    max_font_size = 0
                    for block in blocks:
                        if "lines" in block:
                            for line in block["lines"]:
                                for span in line["spans"]:
                                    if span["size"] > max_font_size:
                                        max_font_size = span["size"]
                                        title = span["text"].strip()

            # Extract authors
            author_str = metadata.get("author", "")
            authors = []
            if author_str:
                # Split by common separators
                authors = [a.strip() for a in re.split(r'[,;]', author_str) if a.strip()]

            # Extract year from creation date or modification date
            year = None
            for date_field in ["creationDate", "modDate"]:
                date_str = metadata.get(date_field, "")
                if date_str:
                    # PDF dates are like D:20231215120000
                    match = re.search(r'D:(\d{4})', date_str)
                    if match:
                        year = int(match.group(1))
                        break

            return PDFMetadata(
                title=title if title else None,
                authors=authors if authors else None,
                year=year,
                num_pages=doc.page_count,
                file_hash=self.compute_file_hash(file_path),
            )

    def extract_page_content(
        self,
        file_path: str,
        page_num: int,
    ) -> PageContent:
        """Extract content from a single page."""
        with fitz.open(file_path) as doc:
            if page_num >= doc.page_count:
                raise ValueError(f"Page {page_num} does not exist")

            page = doc[page_num]
            blocks = []

            # Get detailed block information
            page_dict = page.get_text("dict")

            for block in page_dict["blocks"]:
                if "lines" not in block:
                    continue

                block_text_parts = []
                max_font_size = 0
                is_bold = False

                for line in block["lines"]:
                    line_text_parts = []
                    for span in line["spans"]:
                        line_text_parts.append(span["text"])
                        max_font_size = max(max_font_size, span["size"])
                        if "bold" in span.get("font", "").lower():
                            is_bold = True
                    block_text_parts.append(" ".join(line_text_parts))

                text = "\n".join(block_text_parts).strip()
                if not text:
                    continue

                # Check if this block is a heading
                is_heading = self._is_heading(text, max_font_size, is_bold)

                blocks.append(TextBlock(
                    text=text,
                    page_num=page_num,
                    bbox=tuple(block["bbox"]),
                    font_size=max_font_size,
                    is_bold=is_bold,
                    is_heading=is_heading,
                ))

            # Get full page text
            full_text = page.get_text("text")

            return PageContent(
                page_num=page_num,
                text=full_text,
                blocks=blocks,
            )

    def extract_pages_batch(
        self,
        file_path: str,
        start_page: int = 0,
        end_page: Optional[int] = None,
    ) -> Generator[PageContent, None, None]:
        """Extract content from a batch of pages."""
        with fitz.open(file_path) as doc:
            if end_page is None:
                end_page = doc.page_count
            end_page = min(end_page, doc.page_count)

            for page_num in range(start_page, end_page):
                page = doc[page_num]
                blocks = []

                page_dict = page.get_text("dict")

                for block in page_dict["blocks"]:
                    if "lines" not in block:
                        continue

                    block_text_parts = []
                    max_font_size = 0
                    is_bold = False

                    for line in block["lines"]:
                        line_text_parts = []
                        for span in line["spans"]:
                            line_text_parts.append(span["text"])
                            max_font_size = max(max_font_size, span["size"])
                            if "bold" in span.get("font", "").lower():
                                is_bold = True
                        block_text_parts.append(" ".join(line_text_parts))

                    text = "\n".join(block_text_parts).strip()
                    if not text:
                        continue

                    is_heading = self._is_heading(text, max_font_size, is_bold)

                    blocks.append(TextBlock(
                        text=text,
                        page_num=page_num,
                        bbox=tuple(block["bbox"]),
                        font_size=max_font_size,
                        is_bold=is_bold,
                        is_heading=is_heading,
                    ))

                full_text = page.get_text("text")

                yield PageContent(
                    page_num=page_num,
                    text=full_text,
                    blocks=blocks,
                )

    def get_page_count(self, file_path: str) -> int:
        """Get the number of pages in a PDF."""
        with fitz.open(file_path) as doc:
            return doc.page_count

    def _is_heading(
        self,
        text: str,
        font_size: float,
        is_bold: bool,
    ) -> bool:
        """Determine if text is likely a heading."""
        # Short text with large font or bold
        if len(text) < 100 and (font_size > 12 or is_bold):
            # Check against heading patterns
            for pattern in self.HEADING_PATTERNS:
                if pattern.match(text):
                    return True
            # Check if it's a short bold line
            if is_bold and len(text) < 60:
                return True
        return False
