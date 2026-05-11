"""Tests for the indexer module."""

import json
import os
import tempfile
import pytest

from src.indexer import (
    tokenize,
    tokenize_with_positions,
    build_index,
    save_index,
    load_index,
)
from src.crawler import CrawledPage


# --- tokenize tests ---


class TestTokenize:
    def test_basic_tokenization(self):
        assert tokenize("Hello world") == ["hello", "world"]

    def test_case_insensitive(self):
        assert tokenize("Hello HELLO hello") == ["hello", "hello", "hello"]

    def test_strips_punctuation(self):
        tokens = tokenize("Hello, world! How are you?")
        assert tokens == ["hello", "world", "how", "are", "you"]

    def test_preserves_contractions(self):
        tokens = tokenize("don't can't it's")
        assert "don't" in tokens
        assert "can't" in tokens
        assert "it's" in tokens

    def test_handles_html_entities(self):
        # &amp; -> & (not a word char, ignored), &quot; -> " (not a word char)
        tokens = tokenize("&amp; hello &quot;world&quot;")
        assert "hello" in tokens
        assert "world" in tokens

    def test_empty_text(self):
        assert tokenize("") == []

    def test_whitespace_only(self):
        assert tokenize("   \n  \t  ") == []

    def test_numbers_preserved(self):
        tokens = tokenize("test 123 and 456")
        assert "123" in tokens
        assert "456" in tokens

    def test_unicode_characters(self):
        tokens = tokenize("café résumé naïve")
        assert "café" in tokens
        assert "résumé" in tokens
        assert "naïve" in tokens

    def test_strips_bare_apostrophes(self):
        tokens = tokenize("'hello' 'world'")
        assert tokens == ["hello", "world"]


# --- tokenize_with_positions tests ---


class TestTokenizeWithPositions:
    def test_returns_word_position_pairs(self):
        result = tokenize_with_positions("hello world hello")
        assert result == [("hello", 0), ("world", 1), ("hello", 2)]

    def test_empty_text_returns_empty(self):
        assert tokenize_with_positions("") == []


# --- build_index tests ---


class TestBuildIndex:
    def test_single_page(self):
        pages = [CrawledPage(url="https://example.com/1", text="hello world hello", title="Page 1")]
        index, registry = build_index(pages)

        assert "hello" in index
        assert "world" in index
        assert index["hello"]["https://example.com/1"]["frequency"] == 2
        assert index["hello"]["https://example.com/1"]["positions"] == [0, 2]
        assert index["world"]["https://example.com/1"]["frequency"] == 1
        assert index["world"]["https://example.com/1"]["positions"] == [1]
        assert registry["https://example.com/1"]["title"] == "Page 1"

    def test_multiple_pages_overlapping_words(self):
        pages = [
            CrawledPage(url="https://example.com/1", text="hello world", title="Page 1"),
            CrawledPage(url="https://example.com/2", text="hello again", title="Page 2"),
        ]
        index, registry = build_index(pages)

        assert "hello" in index
        assert "https://example.com/1" in index["hello"]
        assert "https://example.com/2" in index["hello"]
        assert index["hello"]["https://example.com/1"]["frequency"] == 1
        assert index["hello"]["https://example.com/2"]["frequency"] == 1
        # "world" only on page 1
        assert "https://example.com/2" not in index["world"]

    def test_empty_pages_list(self):
        index, registry = build_index([])
        assert index == {}
        assert registry == {}

    def test_page_with_no_text(self):
        pages = [CrawledPage(url="https://example.com/1", text="", title="Empty Page")]
        index, registry = build_index(pages)
        assert index == {}
        assert "https://example.com/1" in registry

    def test_positions_are_correct(self):
        pages = [CrawledPage(
            url="https://example.com/1",
            text="the quick brown fox jumps over the lazy dog",
            title="Test"
        )]
        index, _ = build_index(pages)
        # "the" appears at positions 0 and 6
        assert index["the"]["https://example.com/1"]["frequency"] == 2
        assert index["the"]["https://example.com/1"]["positions"] == [0, 6]


# --- save_index / load_index tests ---


class TestSaveLoadIndex:
    def test_roundtrip(self):
        pages = [
            CrawledPage(url="https://example.com/1", text="hello world", title="Page 1"),
            CrawledPage(url="https://example.com/2", text="hello again", title="Page 2"),
        ]
        index, registry = build_index(pages)

        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "index.json")
            save_index(index, registry, filepath)

            assert os.path.exists(filepath)

            loaded_index, loaded_registry = load_index(filepath)

            assert loaded_index == index
            assert loaded_registry == registry

    def test_creates_parent_directory(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "subdir", "index.json")
            index = {"test": {}}
            registry = {"url": {"title": "Test"}}
            save_index(index, registry, filepath)
            assert os.path.exists(filepath)

    def test_load_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            load_index("/tmp/nonexistent_index_file.json")

    def test_load_corrupt_json(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "bad.json")
            with open(filepath, "w") as f:
                f.write("not valid json at all {{{")

            with pytest.raises(ValueError):
                load_index(filepath)

    def test_load_missing_keys(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "incomplete.json")
            with open(filepath, "w") as f:
                json.dump({"wrong_key": {}}, f)

            with pytest.raises(ValueError):
                load_index(filepath)
