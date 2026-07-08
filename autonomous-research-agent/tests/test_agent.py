"""
Tests for the Autonomous Research Agent.
"""

import asyncio
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.memory import SearchMemory
from agent.source_selector import AVAILABLE_SOURCES
from utils.export import export_summary
from utils.helpers import clean_text, truncate_text, extract_urls


class TestMemory(unittest.TestCase):
    """Test the SearchMemory class."""

    def setUp(self):
        self.temp_file = tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        )
        self.temp_file.write("[]")
        self.temp_file.close()
        self.memory = SearchMemory(filepath=self.temp_file.name)

    def tearDown(self):
        os.unlink(self.temp_file.name)

    def test_store_and_retrieve(self):
        self.memory.store_search(
            query="test query",
            sources=["Web Search"],
            result_count=5,
            summary_preview="Test summary",
        )
        history = self.memory.get_all_searches()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["query"], "test query")

    def test_relevant_context(self):
        self.memory.store_search(
            query="quantum computing advances",
            sources=["Web Search"],
            result_count=5,
            summary_preview="Quantum computing is advancing rapidly.",
        )
        context = self.memory.get_relevant_context("quantum computing 2024")
        self.assertIsNotNone(context)
        self.assertIn("quantum computing", context.lower())

    def test_no_relevant_context(self):
        self.memory.store_search(
            query="cooking recipes",
            sources=["Web Search"],
            result_count=5,
            summary_preview="Best pasta recipes.",
        )
        context = self.memory.get_relevant_context("quantum physics")
        self.assertIsNone(context)

    def test_empty_memory(self):
        history = self.memory.get_all_searches()
        self.assertEqual(len(history), 0)
        context = self.memory.get_relevant_context("anything")
        self.assertIsNone(context)


class TestHelpers(unittest.TestCase):
    """Test helper utilities."""

    def test_clean_text(self):
        text = "  hello    world  \n\n  test  "
        result = clean_text(text)
        self.assertEqual(result, "hello world test")

    def test_truncate_text(self):
        text = "a" * 2000
        result = truncate_text(text, 100)
        self.assertEqual(len(result), 103)  # 100 + "..."
        self.assertTrue(result.endswith("..."))

    def test_truncate_short_text(self):
        text = "short text"
        result = truncate_text(text, 100)
        self.assertEqual(result, "short text")

    def test_extract_urls(self):
        text = "Visit https://example.com and http://test.org/page for more info."
        urls = extract_urls(text)
        self.assertEqual(len(urls), 2)
        self.assertIn("https://example.com", urls)


class TestExport(unittest.TestCase):
    """Test export utilities."""

    def test_export_markdown(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = export_summary(
                summary="# Test\n\nThis is a test.",
                query="test query",
                format_type="markdown",
                output_dir=tmpdir,
            )
            self.assertTrue(path.endswith(".md"))
            self.assertTrue(os.path.exists(path))
            with open(path, "r") as f:
                content = f.read()
            self.assertIn("# Test", content)

    def test_export_pdf(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = export_summary(
                summary="# Test Summary\n\n## Key Points\n\n- Point one\n- Point two\n\nSome regular text.",
                query="test query",
                format_type="pdf",
                output_dir=tmpdir,
            )
            self.assertTrue(path.endswith(".pdf"))
            self.assertTrue(os.path.exists(path))
            # Check file is non-empty
            self.assertGreater(os.path.getsize(path), 0)


class TestSourceSelector(unittest.TestCase):
    """Test source selector configuration."""

    def test_available_sources_exist(self):
        self.assertGreater(len(AVAILABLE_SOURCES), 0)

    def test_source_structure(self):
        for source in AVAILABLE_SOURCES:
            self.assertIn("id", source)
            self.assertIn("name", source)
            self.assertIn("description", source)
            self.assertIn("type", source)

    def test_unique_source_ids(self):
        ids = [s["id"] for s in AVAILABLE_SOURCES]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()