"""Inverted index construction and persistence."""

import json
import re
import html as html_mod
import os
from typing import Dict, List, Tuple

# Type aliases
# InvertedIndex: {word: {url: {"frequency": int, "positions": [int, ...]}}}
# PageRegistry: {url: {"title": str}}


def tokenize(text: str) -> List[str]:
    """Convert text to lowercase tokens, stripping punctuation.

    Preserves contractions like "don't" and "it's".
    Handles HTML entities via html.unescape.
    """
    text = html_mod.unescape(text)
    tokens = re.findall(r"\b[\w']+\b", text.lower())
    return [t.strip("'") for t in tokens if t.strip("'")]


def tokenize_with_positions(text: str) -> List[Tuple[str, int]]:
    """Tokenize and return (word, position) pairs (0-indexed)."""
    words = tokenize(text)
    return [(word, pos) for pos, word in enumerate(words)]


def build_index(pages) -> Tuple[Dict, Dict]:
    """Build an inverted index and page registry from a list of CrawledPage objects.

    Returns (index, registry) where:
        index: {word: {url: {"frequency": int, "positions": [int, ...]}}}
        registry: {url: {"title": str}}
    """
    index: Dict[str, Dict[str, Dict]] = {}
    registry: Dict[str, Dict] = {}

    for page in pages:
        url = page.url
        registry[url] = {"title": page.title}

        tokens_with_pos = tokenize_with_positions(page.text)

        # Gather positions per word for this page
        word_positions: Dict[str, List[int]] = {}
        for word, pos in tokens_with_pos:
            if word not in word_positions:
                word_positions[word] = []
            word_positions[word].append(pos)

        for word, positions in word_positions.items():
            if word not in index:
                index[word] = {}
            index[word][url] = {
                "frequency": len(positions),
                "positions": positions,
            }

    return index, registry


def save_index(index: Dict, registry: Dict, filepath: str) -> None:
    """Serialize the index and registry to a JSON file."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    data = {"index": index, "page_registry": registry}
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_index(filepath: str) -> Tuple[Dict, Dict]:
    """Load the index and registry from a JSON file.

    Raises FileNotFoundError if the file does not exist.
    Raises ValueError if the JSON is malformed.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"Index file not found: {filepath}\n"
            f"Run 'build' first to create the index."
        )
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data["index"], data["page_registry"]
    except (json.JSONDecodeError, KeyError) as e:
        raise ValueError(f"Invalid or corrupt index file: {filepath}\n{e}")
