"""Web crawler for quotes.toscrape.com with politeness delay."""

import time
import requests
from bs4 import BeautifulSoup
from typing import List, Optional, Set

BASE_URL = "https://quotes.toscrape.com"
DEFAULT_DELAY = 6  # seconds between requests
MAX_RETRIES = 2


class CrawledPage:
    """Represents a crawled page with URL, text content, and title."""

    def __init__(self, url: str, text: str, title: str):
        self.url = url
        self.text = text
        self.title = title

    def to_dict(self):
        return {"url": self.url, "text": self.text, "title": self.title}

    def __repr__(self):
        return f"CrawledPage(url={self.url!r}, title={self.title!r})"


def fetch_page(url: str, delay: int = DEFAULT_DELAY) -> str:
    """Fetch a URL and return the HTML content.

    Sleeps for `delay` seconds after the request. Retries once on failure.
    """
    last_exception = None
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            time.sleep(delay)
            return response.text
        except requests.RequestException as e:
            last_exception = e
            if attempt < MAX_RETRIES - 1:
                time.sleep(3)  # backoff before retry

    raise last_exception


def extract_quotes_text(html: str) -> str:
    """Extract all quote text from a quote listing page."""
    soup = BeautifulSoup(html, "html.parser")
    quotes = soup.select("div.quote span.text")
    return " ".join(q.get_text(strip=True) for q in quotes)


def extract_author_urls(html: str) -> Set[str]:
    """Extract unique author page URLs from a quote listing page."""
    soup = BeautifulSoup(html, "html.parser")
    urls = set()
    for link in soup.select("div.quote a[href]"):
        href = link.get("href", "")
        if href.startswith("/author/"):
            urls.add(BASE_URL + href)
    return urls


def extract_next_page_url(html: str) -> Optional[str]:
    """Return the absolute URL of the next page, or None if on the last page."""
    soup = BeautifulSoup(html, "html.parser")
    next_link = soup.select_one("li.next a")
    if next_link:
        return BASE_URL + next_link.get("href", "")
    return None


def extract_author_info(html: str, url: str) -> CrawledPage:
    """Parse an author detail page and return a CrawledPage."""
    soup = BeautifulSoup(html, "html.parser")
    name_el = soup.select_one("h3.author-title")
    desc_el = soup.select_one("div.author-description")
    name = name_el.get_text(strip=True) if name_el else "Unknown Author"
    description = desc_el.get_text(strip=True) if desc_el else ""
    text = f"{name} {description}"
    return CrawledPage(url=url, text=text, title=f"Author: {name}")


def crawl_quotes_toscrape(
    base_url: str = BASE_URL, delay: int = DEFAULT_DELAY
) -> List[CrawledPage]:
    """Crawl all quote listing pages and author pages.

    Returns a list of CrawledPage objects ready for indexing.
    """
    pages: List[CrawledPage] = []
    all_author_urls: Set[str] = set()

    # Crawl quote listing pages
    url = base_url + "/page/1/"
    page_num = 1
    while url:
        print(f"Crawling quote page {page_num}: {url}")
        html = fetch_page(url, delay=delay)
        text = extract_quotes_text(html)
        if text:
            pages.append(
                CrawledPage(url=url, text=text, title=f"Quotes Page {page_num}")
            )
        author_urls = extract_author_urls(html)
        all_author_urls.update(author_urls)
        url = extract_next_page_url(html)
        page_num += 1

    print(f"Found {len(all_author_urls)} unique author pages.")

    # Crawl author pages
    for i, author_url in enumerate(sorted(all_author_urls), 1):
        print(f"Crawling author page {i}/{len(all_author_urls)}: {author_url}")
        try:
            html = fetch_page(author_url, delay=delay)
            page = extract_author_info(html, author_url)
            pages.append(page)
        except requests.RequestException as e:
            print(f"  Warning: failed to fetch {author_url}: {e}")

    print(f"Crawl complete: {len(pages)} pages total.")
    return pages
