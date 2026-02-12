"""Hierarchical chunking service."""

import re
from dataclasses import dataclass, field
from typing import Optional
import tiktoken

from app.config import settings
from app.services.pdf_service import PageContent, TextBlock


@dataclass
class Section:
    """A section in the document hierarchy."""
    title: str
    level: int  # 1 = top level, 2 = subsection, etc.
    page_start: int
    page_end: int = -1
    content: str = ""
    children: list["Section"] = field(default_factory=list)
    parent_path: str = ""

    @property
    def path(self) -> str:
        """Get full section path."""
        if self.parent_path:
            return f"{self.parent_path} > {self.title}"
        return self.title


@dataclass
class ChunkData:
    """Data for a single chunk."""
    text: str
    token_count: int
    page_start: int
    page_end: int
    section_path: Optional[str]
    section_title: Optional[str]
    chunk_index: int


class ChunkingService:
    """Service for hierarchical document chunking."""

    def __init__(self):
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP
        self.max_chunk_size = settings.MAX_CHUNK_SIZE
        self.min_chunk_size = settings.MIN_CHUNK_SIZE

        # Initialize tokenizer
        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        except Exception:
            # Fallback to approximate token counting
            self.tokenizer = None

    def count_tokens(self, text: str) -> int:
        """Count tokens in text."""
        if self.tokenizer:
            return len(self.tokenizer.encode(text))
        # Approximate: ~4 chars per token
        return len(text) // 4

    def build_section_hierarchy(
        self,
        pages: list[PageContent],
    ) -> list[Section]:
        """Build section hierarchy from pages."""
        sections: list[Section] = []
        current_section: Optional[Section] = None
        section_stack: list[Section] = []  # Stack for hierarchy tracking

        for page in pages:
            for block in page.blocks:
                if block.is_heading:
                    # Determine heading level based on font size
                    level = self._get_heading_level(block.font_size, block.text)

                    new_section = Section(
                        title=block.text.strip()[:200],  # Limit title length
                        level=level,
                        page_start=page.page_num,
                    )

                    # Find appropriate parent
                    while section_stack and section_stack[-1].level >= level:
                        popped = section_stack.pop()
                        popped.page_end = page.page_num

                    if section_stack:
                        parent = section_stack[-1]
                        new_section.parent_path = parent.path
                        parent.children.append(new_section)
                    else:
                        sections.append(new_section)

                    section_stack.append(new_section)
                    current_section = new_section
                else:
                    # Add content to current section
                    if current_section:
                        current_section.content += block.text + "\n"

        # Close all remaining sections
        if pages:
            last_page = pages[-1].page_num
            for section in section_stack:
                if section.page_end == -1:
                    section.page_end = last_page

        # If no sections were detected, create pseudo-sections by page ranges
        if not sections:
            sections = self._create_pseudo_sections(pages)

        return sections

    def chunk_document(
        self,
        pages: list[PageContent],
        start_index: int = 0,
    ) -> list[ChunkData]:
        """Chunk document with hierarchical awareness."""
        # Build section hierarchy
        sections = self.build_section_hierarchy(pages)

        # Flatten pages into continuous text with page markers
        page_texts = []
        for page in pages:
            page_texts.append({
                "page_num": page.page_num,
                "text": page.text,
            })

        # Generate chunks
        chunks = self._generate_chunks(
            page_texts=page_texts,
            sections=sections,
            start_index=start_index,
        )

        return chunks

    def _generate_chunks(
        self,
        page_texts: list[dict],
        sections: list[Section],
        start_index: int,
    ) -> list[ChunkData]:
        """Generate chunks from page texts with section awareness."""
        chunks = []
        chunk_index = start_index

        # Build a mapping of page ranges to sections
        section_map = self._build_section_map(sections)

        # Combine all text with page boundaries
        current_chunk_text = ""
        current_chunk_pages = []

        for page_data in page_texts:
            page_num = page_data["page_num"]
            page_text = page_data["text"].strip()

            if not page_text:
                continue

            # Split page text into paragraphs
            paragraphs = self._split_into_paragraphs(page_text)

            for para in paragraphs:
                para_tokens = self.count_tokens(para)
                current_tokens = self.count_tokens(current_chunk_text)

                # If adding this paragraph would exceed max size, finalize chunk
                if current_tokens + para_tokens > self.max_chunk_size and current_chunk_text:
                    chunk = self._create_chunk(
                        text=current_chunk_text,
                        pages=current_chunk_pages,
                        section_map=section_map,
                        chunk_index=chunk_index,
                    )
                    chunks.append(chunk)
                    chunk_index += 1

                    # Start new chunk with overlap
                    overlap_text = self._get_overlap_text(current_chunk_text)
                    current_chunk_text = overlap_text + para
                    current_chunk_pages = [current_chunk_pages[-1]] if current_chunk_pages else [page_num]
                    if page_num not in current_chunk_pages:
                        current_chunk_pages.append(page_num)
                else:
                    current_chunk_text += ("\n\n" if current_chunk_text else "") + para
                    if page_num not in current_chunk_pages:
                        current_chunk_pages.append(page_num)

                # If we've reached target size, consider finalizing
                if self.count_tokens(current_chunk_text) >= self.chunk_size:
                    chunk = self._create_chunk(
                        text=current_chunk_text,
                        pages=current_chunk_pages,
                        section_map=section_map,
                        chunk_index=chunk_index,
                    )
                    chunks.append(chunk)
                    chunk_index += 1

                    overlap_text = self._get_overlap_text(current_chunk_text)
                    current_chunk_text = overlap_text
                    current_chunk_pages = [current_chunk_pages[-1]] if current_chunk_pages else []

        # Finalize last chunk
        if current_chunk_text and self.count_tokens(current_chunk_text) >= self.min_chunk_size:
            chunk = self._create_chunk(
                text=current_chunk_text,
                pages=current_chunk_pages,
                section_map=section_map,
                chunk_index=chunk_index,
            )
            chunks.append(chunk)

        return chunks

    def _create_chunk(
        self,
        text: str,
        pages: list[int],
        section_map: dict,
        chunk_index: int,
    ) -> ChunkData:
        """Create a chunk with metadata."""
        # Find section for this page range
        section_path = None
        section_title = None

        if pages:
            mid_page = pages[len(pages) // 2]
            for (start, end), section in section_map.items():
                if start <= mid_page <= end:
                    section_path = section.path
                    section_title = section.title
                    break

        return ChunkData(
            text=text.strip(),
            token_count=self.count_tokens(text),
            page_start=min(pages) if pages else 0,
            page_end=max(pages) if pages else 0,
            section_path=section_path,
            section_title=section_title,
            chunk_index=chunk_index,
        )

    def _build_section_map(
        self,
        sections: list[Section],
    ) -> dict[tuple[int, int], Section]:
        """Build a map of page ranges to sections."""
        section_map = {}

        def add_sections(secs: list[Section]):
            for section in secs:
                end = section.page_end if section.page_end >= 0 else section.page_start
                section_map[(section.page_start, end)] = section
                if section.children:
                    add_sections(section.children)

        add_sections(sections)
        return section_map

    def _split_into_paragraphs(self, text: str) -> list[str]:
        """Split text into paragraphs."""
        # Split on double newlines or other paragraph markers
        paragraphs = re.split(r'\n\s*\n', text)
        return [p.strip() for p in paragraphs if p.strip()]

    def _get_overlap_text(self, text: str) -> str:
        """Get overlap text from the end of a chunk."""
        if not text:
            return ""

        # Get approximately overlap tokens worth of text from the end
        words = text.split()
        overlap_words = []
        token_count = 0

        for word in reversed(words):
            word_tokens = self.count_tokens(word)
            if token_count + word_tokens > self.chunk_overlap:
                break
            overlap_words.insert(0, word)
            token_count += word_tokens

        return " ".join(overlap_words)

    def _get_heading_level(self, font_size: float, text: str) -> int:
        """Determine heading level from font size and text."""
        # Check for numbered headings
        if re.match(r'^(\d+\.)+\s+', text):
            # Count dots to determine level
            dots = text.count('.')
            return min(dots, 4)

        # Base on font size
        if font_size >= 16:
            return 1
        elif font_size >= 14:
            return 2
        elif font_size >= 12:
            return 3
        return 4

    def _create_pseudo_sections(
        self,
        pages: list[PageContent],
    ) -> list[Section]:
        """Create pseudo-sections when no headings detected."""
        if not pages:
            return []

        # Create sections every N pages
        section_size = 5
        sections = []

        for i in range(0, len(pages), section_size):
            end_idx = min(i + section_size - 1, len(pages) - 1)
            section = Section(
                title=f"Pages {pages[i].page_num + 1}-{pages[end_idx].page_num + 1}",
                level=1,
                page_start=pages[i].page_num,
                page_end=pages[end_idx].page_num,
            )
            for page in pages[i:end_idx + 1]:
                section.content += page.text + "\n"
            sections.append(section)

        return sections
