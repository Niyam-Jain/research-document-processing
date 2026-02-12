"""Tests for chunking service."""

import pytest
from app.services.chunking_service import ChunkingService, Section
from app.services.pdf_service import PageContent, TextBlock


class TestChunkingService:
    """Test cases for ChunkingService."""

    def test_count_tokens_basic(self):
        """Test basic token counting."""
        service = ChunkingService()
        text = "Hello world, this is a test."
        count = service.count_tokens(text)
        assert count > 0
        assert count < 20  # Should be reasonable for this short text

    def test_count_tokens_empty(self):
        """Test token counting with empty string."""
        service = ChunkingService()
        count = service.count_tokens("")
        assert count == 0

    def test_split_into_paragraphs(self):
        """Test paragraph splitting."""
        service = ChunkingService()
        text = """First paragraph here.

Second paragraph here.

Third paragraph here."""
        paragraphs = service._split_into_paragraphs(text)
        assert len(paragraphs) == 3
        assert "First" in paragraphs[0]
        assert "Second" in paragraphs[1]
        assert "Third" in paragraphs[2]

    def test_get_heading_level_numbered(self):
        """Test heading level detection for numbered headings."""
        service = ChunkingService()

        # Simple numbered heading
        level = service._get_heading_level(14.0, "1. Introduction")
        assert level == 1

        # Multi-level numbered heading
        level = service._get_heading_level(12.0, "1.2.3 Methods")
        assert level == 3

    def test_build_section_hierarchy_simple(self):
        """Test section hierarchy building with simple headings."""
        service = ChunkingService()

        pages = [
            PageContent(
                page_num=0,
                text="Introduction text here.",
                blocks=[
                    TextBlock(
                        text="1. Introduction",
                        page_num=0,
                        bbox=(0, 0, 100, 20),
                        font_size=16,
                        is_bold=True,
                        is_heading=True,
                    ),
                    TextBlock(
                        text="Introduction text here.",
                        page_num=0,
                        bbox=(0, 20, 100, 40),
                        font_size=12,
                        is_bold=False,
                        is_heading=False,
                    ),
                ],
            ),
            PageContent(
                page_num=1,
                text="Methods text here.",
                blocks=[
                    TextBlock(
                        text="2. Methods",
                        page_num=1,
                        bbox=(0, 0, 100, 20),
                        font_size=16,
                        is_bold=True,
                        is_heading=True,
                    ),
                    TextBlock(
                        text="Methods text here.",
                        page_num=1,
                        bbox=(0, 20, 100, 40),
                        font_size=12,
                        is_bold=False,
                        is_heading=False,
                    ),
                ],
            ),
        ]

        sections = service.build_section_hierarchy(pages)
        assert len(sections) >= 2
        assert sections[0].title == "1. Introduction"
        assert sections[1].title == "2. Methods"

    def test_create_pseudo_sections(self):
        """Test pseudo-section creation when no headings detected."""
        service = ChunkingService()

        pages = [
            PageContent(
                page_num=i,
                text=f"Content for page {i}.",
                blocks=[
                    TextBlock(
                        text=f"Content for page {i}.",
                        page_num=i,
                        bbox=(0, 0, 100, 20),
                        font_size=12,
                        is_bold=False,
                        is_heading=False,
                    ),
                ],
            )
            for i in range(10)
        ]

        sections = service._create_pseudo_sections(pages)
        assert len(sections) >= 2  # Should create at least 2 sections for 10 pages
        assert "Pages" in sections[0].title

    def test_chunk_document_basic(self):
        """Test basic document chunking."""
        service = ChunkingService()
        service.chunk_size = 50  # Small chunk size for testing
        service.chunk_overlap = 10

        # Create a simple page with enough content
        content = "This is a test paragraph. " * 20
        pages = [
            PageContent(
                page_num=0,
                text=content,
                blocks=[
                    TextBlock(
                        text=content,
                        page_num=0,
                        bbox=(0, 0, 100, 100),
                        font_size=12,
                        is_bold=False,
                        is_heading=False,
                    ),
                ],
            ),
        ]

        chunks = service.chunk_document(pages)
        assert len(chunks) > 0
        assert all(chunk.token_count > 0 for chunk in chunks)
        assert all(chunk.page_start == 0 for chunk in chunks)
        assert all(chunk.page_end == 0 for chunk in chunks)

    def test_chunk_index_continuity(self):
        """Test that chunk indices are continuous."""
        service = ChunkingService()
        service.chunk_size = 50

        content = "Test content paragraph. " * 30
        pages = [
            PageContent(
                page_num=0,
                text=content,
                blocks=[
                    TextBlock(
                        text=content,
                        page_num=0,
                        bbox=(0, 0, 100, 100),
                        font_size=12,
                        is_bold=False,
                        is_heading=False,
                    ),
                ],
            ),
        ]

        chunks = service.chunk_document(pages)
        indices = [chunk.chunk_index for chunk in chunks]
        expected = list(range(len(chunks)))
        assert indices == expected

    def test_get_overlap_text(self):
        """Test overlap text extraction."""
        service = ChunkingService()
        service.chunk_overlap = 10

        text = "This is a sample text with multiple words for testing overlap functionality."
        overlap = service._get_overlap_text(text)

        assert len(overlap) > 0
        assert overlap.endswith("functionality.")
