"""Crawl4AI wrapper for URL and file content extraction."""

import os

from crawl4ai import AsyncWebCrawler
from crawl4ai.async_crawler_strategy import AsyncHTTPCrawlerStrategy


async def crawl_url(url: str, max_chars: int = 50000) -> dict:
    """Crawl a URL and extract text content.

    Uses Crawl4AI with HTTP strategy (no Playwright/browser needed).

    Returns:
        dict with keys: content (str), content_size (int), title (str)

    Raises:
        RuntimeError: If the crawl fails.
    """
    strategy = AsyncHTTPCrawlerStrategy()
    async with AsyncWebCrawler(crawler_strategy=strategy) as crawler:
        result = await crawler.arun(url=url)
        if not result.success:
            raise RuntimeError(f"Failed to crawl URL: {url}")

        content = result.markdown_v2.raw_markdown or ""
        content = content[:max_chars]
        title = (result.metadata or {}).get("title", "") or ""

        return {
            "content": content,
            "content_size": len(content),
            "title": title,
        }


async def extract_file(file_path: str, max_chars: int = 50000) -> dict:
    """Extract content from a local file.

    For text files, reads directly. Returns dict with same shape as crawl_url.
    """
    if not os.path.exists(file_path):
        raise RuntimeError(f"File not found: {file_path}")

    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read(max_chars)

    return {
        "content": content,
        "content_size": len(content),
        "title": os.path.basename(file_path),
    }
