"""Search logic and formatted output."""

from typing import Dict, List


def search(index: Dict, registry: Dict, query_words: List[str]) -> List[Dict]:
    """Find pages containing ALL query words (AND semantics).

    Args:
        index: Inverted index {word: {url: {frequency, positions}}}
        registry: Page registry {url: {title}}
        query_words: List of words to search for

    Returns:
        List of {url, title, frequency_total} sorted by frequency descending.
        Empty list if any query word is not in the index.
    """
    if not query_words:
        return []

    query_words = [w.lower() for w in query_words]

    # Collect URL sets for each query word
    url_sets = []
    for word in query_words:
        if word not in index:
            return []
        url_sets.append(set(index[word].keys()))

    # Intersection — pages containing ALL words
    matching_urls = url_sets[0]
    for s in url_sets[1:]:
        matching_urls = matching_urls & s

    if not matching_urls:
        return []

    # Build results sorted by total frequency
    results = []
    for url in matching_urls:
        total_freq = sum(
            index[word][url]["frequency"] for word in query_words if url in index[word]
        )
        results.append(
            {
                "url": url,
                "title": registry.get(url, {}).get("title", url),
                "frequency_total": total_freq,
            }
        )

    results.sort(key=lambda r: r["frequency_total"], reverse=True)
    return results


def print_entry(index: Dict, registry: Dict, word: str) -> None:
    """Print the inverted index entry for a single word."""
    word = word.lower()
    if word not in index:
        print(f'Word "{word}" not found in index.')
        return

    entry = index[word]
    total_pages = len(entry)
    total_occurrences = sum(p["frequency"] for p in entry.values())
    print(f'Word: "{word}"')
    print(f"  Total occurrences: {total_occurrences}")
    print(f"  Pages: {total_pages}")
    print(f"  Details:")
    for url, posting in sorted(entry.items()):
        title = registry.get(url, {}).get("title", url)
        freq = posting["frequency"]
        positions = posting["positions"]
        pos_preview = positions[:10]
        pos_str = str(pos_preview).rstrip("]") + (
            ", ...]" if len(positions) > 10 else "]"
        )
        print(f"    {title}")
        print(f"      URL: {url}")
        print(f"      Frequency: {freq}, Positions: {pos_str}")


def print_search_results(results: List[Dict], query_words: List[str]) -> None:
    """Print formatted search results."""
    query_str = " ".join(query_words)
    if not results:
        print(f'No pages found containing all words: "{query_str}"')
        return

    print(f'Results for query: "{query_str}"')
    print(f"  {len(results)} page(s) found:\n")
    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['title']}")
        print(f"     URL: {r['url']}")
        print(f"     Combined frequency: {r['frequency_total']}")
