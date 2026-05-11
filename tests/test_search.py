"""Tests for the search module."""

import pytest
from src.search import search, print_entry, print_search_results


# Sample test index and registry
@pytest.fixture
def sample_index():
    return {
        "hello": {
            "https://example.com/1": {"frequency": 2, "positions": [0, 3]},
            "https://example.com/2": {"frequency": 1, "positions": [0]},
        },
        "world": {
            "https://example.com/1": {"frequency": 1, "positions": [1]},
        },
        "again": {
            "https://example.com/2": {"frequency": 1, "positions": [1]},
        },
        "common": {
            "https://example.com/1": {"frequency": 3, "positions": [2, 4, 6]},
            "https://example.com/2": {"frequency": 2, "positions": [2, 5]},
            "https://example.com/3": {"frequency": 1, "positions": [0]},
        },
    }


@pytest.fixture
def sample_registry():
    return {
        "https://example.com/1": {"title": "Page 1"},
        "https://example.com/2": {"title": "Page 2"},
        "https://example.com/3": {"title": "Page 3"},
    }


# --- search tests ---


class TestSearch:
    def test_single_word(self, sample_index, sample_registry):
        results = search(sample_index, sample_registry, ["hello"])
        assert len(results) == 2
        urls = {r["url"] for r in results}
        assert "https://example.com/1" in urls
        assert "https://example.com/2" in urls

    def test_and_two_words(self, sample_index, sample_registry):
        # Only page 1 has both "hello" and "world"
        results = search(sample_index, sample_registry, ["hello", "world"])
        assert len(results) == 1
        assert results[0]["url"] == "https://example.com/1"

    def test_and_three_words(self, sample_index, sample_registry):
        # No page has "hello", "world", and "again"
        results = search(sample_index, sample_registry, ["hello", "world", "again"])
        assert results == []

    def test_no_results_for_missing_word(self, sample_index, sample_registry):
        results = search(sample_index, sample_registry, ["nonexistent"])
        assert results == []

    def test_case_insensitive(self, sample_index, sample_registry):
        results = search(sample_index, sample_registry, ["HELLO"])
        assert len(results) == 2

    def test_empty_query(self, sample_index, sample_registry):
        results = search(sample_index, sample_registry, [])
        assert results == []

    def test_sort_by_frequency_descending(self, sample_index, sample_registry):
        results = search(sample_index, sample_registry, ["common"])
        assert len(results) == 3
        assert results[0]["frequency_total"] >= results[1]["frequency_total"]
        assert results[1]["frequency_total"] >= results[2]["frequency_total"]
        assert results[0]["frequency_total"] == 3  # page 1

    def test_results_include_title(self, sample_index, sample_registry):
        results = search(sample_index, sample_registry, ["hello"])
        for r in results:
            assert "title" in r
            assert "url" in r
            assert "frequency_total" in r


# --- print_entry tests ---


class TestPrintEntry:
    def test_existing_word(self, capsys, sample_index, sample_registry):
        print_entry(sample_index, sample_registry, "hello")
        captured = capsys.readouterr().out
        assert '"hello"' in captured
        assert "Total occurrences: 3" in captured
        assert "Pages: 2" in captured

    def test_nonexistent_word(self, capsys, sample_index, sample_registry):
        print_entry(sample_index, sample_registry, "nonexistent")
        captured = capsys.readouterr().out
        assert "not found" in captured.lower()

    def test_case_insensitive_lookup(self, capsys, sample_index, sample_registry):
        print_entry(sample_index, sample_registry, "HELLO")
        captured = capsys.readouterr().out
        assert '"hello"' in captured


# --- print_search_results tests ---


class TestPrintSearchResults:
    def test_with_results(self, capsys):
        results = [
            {"url": "https://example.com/1", "title": "Page 1", "frequency_total": 5},
            {"url": "https://example.com/2", "title": "Page 2", "frequency_total": 3},
        ]
        print_search_results(results, ["hello", "world"])
        captured = capsys.readouterr().out
        assert "2 page(s) found" in captured
        assert "Page 1" in captured
        assert "Page 2" in captured

    def test_no_results(self, capsys):
        print_search_results([], ["nonexistent"])
        captured = capsys.readouterr().out
        assert "No pages found" in captured
