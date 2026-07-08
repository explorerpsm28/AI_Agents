"""
Content Scraper - Extracts content from web pages.

Fetches full page content from URLs and extracts the main text
content for analysis.
"""

import asyncio
import re
from typing import Any, Dict, List

import aiohttp
from bs4 import BeautifulSoup


class ContentScraper:
    """Scrapes and extracts content from search result URLs."""

    def __init__(self, max_content_length: int = 3000):
        self.max_content_length = max_content_length
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }

    async def scrape_all(
        self, search_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Scrape content from all search results in parallel.

        Args:
            search_results: List of search results with URLs

        Returns:
            Enriched results with extracted content
        """
        # Limit concurrent scraping to avoid overwhelming servers
        semaphore = asyncio.Semaphore(5)

        async def scrape_with_limit(result):
            async with semaphore:
                return await self._scrape_single(result)

        tasks = [scrape_with_limit(r) for r in search_results]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        enriched = []
        for result in results:
            if isinstance(result, Exception):
                continue
            if result and result.get("content"):
                enriched.append(result)

        return enriched

    async def _scrape_single(
        self, result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Scrape content from a single URL.

        Args:
            result: Search result dictionary with 'url' key

        Returns:
            Enriched result with 'content' field
        """
        url = result.get("url", "")
        if not url:
            return {**result, "content": result.get("snippet", "")}

        # Skip URLs that are likely to be problematic
        skip_patterns = [".pdf", ".zip", ".tar", ".gz", ".exe", ".dmg"]
        if any(url.lower().endswith(p) for p in skip_patterns):
            return {**result, "content": result.get("snippet", "")}

        try:
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(
                headers=self.headers, timeout=timeout
            ) as session:
                async with session.get(url, allow_redirects=True, ssl=False) as resp:
                    if resp.status != 200:
                        return {**result, "content": result.get("snippet", "")}

                    content_type = resp.headers.get("content-type", "")
                    if "text/html" not in content_type and "text/plain" not in content_type:
                        return {**result, "content": result.get("snippet", "")}

                    html_content = await resp.text(errors="ignore")

            # Extract meaningful text content
            extracted = self._extract_text(html_content)

            if not extracted or len(extracted.strip()) < 50:
                extracted = result.get("snippet", "")

            return {**result, "content": extracted[:self.max_content_length]}

        except Exception:
            return {**result, "content": result.get("snippet", "")}

    def _extract_text(self, html: str) -> str:
        """
        Extract main text content from HTML.

        Args:
            html: Raw HTML string

        Returns:
            Cleaned text content
        """
        try:
            soup = BeautifulSoup(html, "lxml")

            # Remove script, style, nav, footer, header elements
            for tag in soup.find_all(
                ["script", "style", "nav", "footer", "header", "aside",
                 "iframe", "noscript", "form"]
            ):
                tag.decompose()

            # Try to find main content areas
            main_content = None
            for selector in ["main", "article", '[role="main"]',
                             ".content", "#content", ".post-content",
                             ".article-body", ".entry-content"]:
                main_content = soup.select_one(selector)
                if main_content:
                    break

            if main_content:
                text = main_content.get_text(separator="\n", strip=True)
            else:
                body = soup.find("body")
                if body:
                    text = body.get_text(separator="\n", strip=True)
                else:
                    text = soup.get_text(separator="\n", strip=True)

            # Clean up the text
            lines = text.split("\n")
            cleaned_lines = []
            for line in lines:
                line = line.strip()
                if len(line) > 20:  # Skip very short lines (likely nav items)
                    cleaned_lines.append(line)

            text = "\n".join(cleaned_lines)

            # Remove excessive whitespace
            text = re.sub(r"\n{3,}", "\n\n", text)
            text = re.sub(r" {2,}", " ", text)

            return text.strip()

        except Exception:
            return ""