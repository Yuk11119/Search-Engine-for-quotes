#!/usr/bin/env python3
"""Entry point for the quotes.toscrape.com search engine."""

import argparse
import sys
from pathlib import Path

from src.crawler import crawl_quotes_toscrape
from src.indexer import build_index, save_index, load_index
from src.search import search, print_entry, print_search_results

DEFAULT_INDEX_PATH = str(Path(__file__).parent.parent / "data" / "index.json")


def cmd_build(args):
    """Crawl the website and build the inverted index."""
    print("Starting crawl...")
    pages = crawl_quotes_toscrape()
    print(f"\nBuilding index from {len(pages)} pages...")
    index, registry = build_index(pages)
    print(f"Index built: {len(index)} unique words across {len(registry)} pages.")
    save_index(index, registry, DEFAULT_INDEX_PATH)
    print(f"Index saved to {DEFAULT_INDEX_PATH}")


def cmd_load(args):
    """Load the index from the file system."""
    index, registry = load_index(DEFAULT_INDEX_PATH)
    total_postings = sum(len(pages) for pages in index.values())
    print(f"Loaded index from {DEFAULT_INDEX_PATH}")
    print(f"  Unique words: {len(index)}")
    print(f"  Pages indexed: {len(registry)}")
    print(f"  Total postings: {total_postings}")


def cmd_print(args):
    """Print the inverted index entry for a word."""
    index, registry = load_index(DEFAULT_INDEX_PATH)
    print_entry(index, registry, args.word)


def cmd_find(args):
    """Find pages containing all query words."""
    index, registry = load_index(DEFAULT_INDEX_PATH)
    results = search(index, registry, args.words)
    print_search_results(results, args.words)


def main():
    parser = argparse.ArgumentParser(
        description="Search engine for quotes.toscrape.com"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("build", help="Crawl the website and build the index")

    subparsers.add_parser("load", help="Load the index from the file system")

    p_print = subparsers.add_parser("print", help="Print index entry for a word")
    p_print.add_argument("word", type=str, help="Word to look up")

    p_find = subparsers.add_parser(
        "find", help="Find pages containing all query words"
    )
    p_find.add_argument(
        "words", type=str, nargs="+", help="Words to search for (AND logic)"
    )

    args = parser.parse_args()

    commands = {
        "build": cmd_build,
        "load": cmd_load,
        "print": cmd_print,
        "find": cmd_find,
    }

    commands[args.command](args)


if __name__ == "__main__":
    main()
