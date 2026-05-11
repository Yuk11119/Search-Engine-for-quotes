"""Tests for the crawler module."""

import pytest
from unittest.mock import patch, Mock, call
import requests

from src.crawler import (
    fetch_page,
    extract_quotes_text,
    extract_author_urls,
    extract_next_page_url,
    extract_author_info,
    crawl_quotes_toscrape,
    CrawledPage,
    BASE_URL,
    DEFAULT_DELAY,
)


SAMPLE_QUOTE_PAGE = """
<html>
<body>
<div class="quote">
  <span class="text" itemprop="text">"The world as we have created it is a process of our thinking. It cannot be changed without changing our thinking."</span>
  <span>by <small class="author" itemprop="author">Albert Einstein</small>
    <a href="/author/Albert-Einstein">(about)</a>
  </span>
  <div class="tags">
    Tags:
    <a class="tag" href="/tag/world/">world</a>
    <a class="tag" href="/tag/thinking/">thinking</a>
  </div>
</div>
<div class="quote">
  <span class="text" itemprop="text">"It is our choices, Harry, that show what we truly are, far more than our abilities."</span>
  <span>by <small class="author" itemprop="author">J.K. Rowling</small>
    <a href="/author/J-K-Rowling">(about)</a>
  </span>
  <div class="tags">
    Tags:
    <a class="tag" href="/tag/choices/">choices</a>
    <a class="tag" href="/tag/abilities/">abilities</a>
  </div>
</div>
<nav>
  <ul class="pager">
    <li class="next">
      <a href="/page/2/">Next <span aria-hidden="true">&rarr;</span></a>
    </li>
  </ul>
</nav>
</body>
</html>
"""

SAMPLE_LAST_PAGE = """
<html>
<body>
<div class="quote">
  <span class="text" itemprop="text">"This is the last quote."</span>
  <span>by <small class="author" itemprop="author">Last Author</small>
    <a href="/author/Last-Author">(about)</a>
  </span>
</div>
<nav>
  <ul class="pager">
  </ul>
</nav>
</body>
</html>
"""

SAMPLE_EMPTY_PAGE = """
<html>
<body>
<p>No quotes here.</p>
</body>
</html>
"""

SAMPLE_AUTHOR_PAGE = """
<html>
<body>
<h3 class="author-title">Albert Einstein</h3>
<div class="author-description">
  Albert Einstein was a German-born theoretical physicist who developed the theory of relativity.
  He is best known for his mass-energy equivalence formula E = mc squared.
</div>
</body>
</html>
"""


# --- fetch_page tests ---


class TestFetchPage:
    @patch("src.crawler.requests.get")
    @patch("src.crawler.time.sleep")
    def test_fetch_page_success(self, mock_sleep, mock_get):
        mock_response = Mock()
        mock_response.text = "<html>test</html>"
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        result = fetch_page("https://example.com", delay=0)

        assert result == "<html>test</html>"
        mock_get.assert_called_once_with("https://example.com", timeout=30)
        mock_sleep.assert_called_once_with(0)

    @patch("src.crawler.requests.get")
    @patch("src.crawler.time.sleep")
    def test_fetch_page_retry_on_failure(self, mock_sleep, mock_get):
        # First call fails, second succeeds
        fail_response = Mock()
        fail_response.raise_for_status.side_effect = requests.HTTPError("500")
        success_response = Mock()
        success_response.text = "<html>ok</html>"
        success_response.raise_for_status.return_value = None
        mock_get.side_effect = [fail_response, success_response]

        result = fetch_page("https://example.com", delay=0)

        assert result == "<html>ok</html>"
        assert mock_get.call_count == 2

    @patch("src.crawler.requests.get")
    @patch("src.crawler.time.sleep")
    def test_fetch_page_all_retries_fail(self, mock_sleep, mock_get):
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = requests.HTTPError("500")
        mock_get.return_value = mock_response

        with pytest.raises(requests.HTTPError):
            fetch_page("https://example.com", delay=0)


# --- extract_quotes_text tests ---


class TestExtractQuotesText:
    def test_extracts_all_quote_texts(self):
        text = extract_quotes_text(SAMPLE_QUOTE_PAGE)
        assert "The world as we have created it" in text
        assert "It is our choices, Harry" in text

    def test_returns_empty_string_for_no_quotes(self):
        text = extract_quotes_text(SAMPLE_EMPTY_PAGE)
        assert text == ""

    def test_handles_malformed_quote(self):
        html = '<div class="quote"><span class="text">Valid</span></div><div class="quote">No text here</div>'
        text = extract_quotes_text(html)
        assert "Valid" in text


# --- extract_author_urls tests ---


class TestExtractAuthorUrls:
    def test_extracts_author_urls(self):
        urls = extract_author_urls(SAMPLE_QUOTE_PAGE)
        assert f"{BASE_URL}/author/Albert-Einstein" in urls
        assert f"{BASE_URL}/author/J-K-Rowling" in urls

    def test_deduplicates_urls(self):
        html = """
        <div class="quote">
          <a href="/author/Same-Author">(about)</a>
          <a href="/author/Same-Author">(about)</a>
        </div>
        <div class="quote">
          <a href="/author/Same-Author">(about)</a>
        </div>
        """
        urls = extract_author_urls(html)
        assert len(urls) == 1

    def test_ignores_non_author_links(self):
        html = """
        <div class="quote">
          <a href="/tag/some-tag/">tag</a>
          <a href="https://external.com">external</a>
        </div>
        """
        urls = extract_author_urls(html)
        assert len(urls) == 0

    def test_empty_page_returns_empty_set(self):
        urls = extract_author_urls(SAMPLE_EMPTY_PAGE)
        assert urls == set()


# --- extract_next_page_url tests ---


class TestExtractNextPageUrl:
    def test_returns_next_url(self):
        url = extract_next_page_url(SAMPLE_QUOTE_PAGE)
        assert url == f"{BASE_URL}/page/2/"

    def test_returns_none_on_last_page(self):
        url = extract_next_page_url(SAMPLE_LAST_PAGE)
        assert url is None

    def test_returns_none_when_no_pager(self):
        url = extract_next_page_url(SAMPLE_EMPTY_PAGE)
        assert url is None


# --- extract_author_info tests ---


class TestExtractAuthorInfo:
    def test_extracts_author_name_and_description(self):
        page = extract_author_info(SAMPLE_AUTHOR_PAGE, f"{BASE_URL}/author/Albert-Einstein")
        assert page.url == f"{BASE_URL}/author/Albert-Einstein"
        assert page.title == "Author: Albert Einstein"
        assert "Albert Einstein" in page.text
        assert "theory of relativity" in page.text

    def test_handles_missing_author_title(self):
        html = '<html><body><div class="author-description">Bio text here.</div></body></html>'
        page = extract_author_info(html, f"{BASE_URL}/author/Unknown")
        assert page.title == "Author: Unknown Author"
        assert "Bio text here" in page.text

    def test_handles_missing_description(self):
        html = '<html><body><h3 class="author-title">No Bio Author</h3></body></html>'
        page = extract_author_info(html, f"{BASE_URL}/author/No-Bio-Author")
        assert "No Bio Author" in page.text


# --- crawl_quotes_toscrape integration tests ---


class TestCrawlQuotesToscrape:
    @patch("src.crawler.time.sleep")
    @patch("src.crawler.fetch_page")
    def test_crawls_all_pages(self, mock_fetch, mock_sleep):
        # Two quote listing pages, then last page
        mock_fetch.side_effect = [
            SAMPLE_QUOTE_PAGE,          # page 1
            SAMPLE_LAST_PAGE,           # page 2
            SAMPLE_AUTHOR_PAGE,         # Albert Einstein
            SAMPLE_AUTHOR_PAGE,         # J.K. Rowling (reused fixture)
            SAMPLE_AUTHOR_PAGE,         # Last Author (reused fixture)
        ]

        pages = crawl_quotes_toscrape(delay=0)

        assert len(pages) >= 2  # at least the 2 quote pages
        # Verify quote pages were indexed
        url_paths = [p.url for p in pages]
        assert f"{BASE_URL}/page/1/" in url_paths
        assert f"{BASE_URL}/page/2/" in url_paths

    @patch("src.crawler.time.sleep")
    @patch("src.crawler.fetch_page")
    def test_handles_author_page_failure(self, mock_fetch, mock_sleep):
        def side_effect(url, delay=0):
            if "page/1" in url:
                return SAMPLE_QUOTE_PAGE
            if "page/2" in url:
                return SAMPLE_LAST_PAGE
            if "author" in url:
                raise requests.ConnectionError("Connection refused")
            return ""

        mock_fetch.side_effect = side_effect

        pages = crawl_quotes_toscrape(delay=0)
        # Should still have quote pages even if author pages fail
        quote_pages = [p for p in pages if "/page/" in p.url]
        assert len(quote_pages) == 2


# --- CrawledPage tests ---


class TestCrawledPage:
    def test_constructor_and_to_dict(self):
        page = CrawledPage(url="https://example.com", text="Hello world", title="Test")
        d = page.to_dict()
        assert d == {"url": "https://example.com", "text": "Hello world", "title": "Test"}

    def test_repr(self):
        page = CrawledPage(url="https://example.com", text="Hello", title="Test")
        assert "example.com" in repr(page)
        assert "Test" in repr(page)
