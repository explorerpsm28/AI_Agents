"""
Parallel Searcher - Concurrent search across multiple sources.

Implements search adapters for each supported source and runs
them in parallel using asyncio.
"""

import asyncio
import urllib.parse
from typing import Any, Dict, List

import aiohttp
from duckduckgo_search import DDGS


class ParallelSearcher:
    """Searches multiple sources concurrently."""

    def __init__(self, max_results: int = 5):
        self.max_results = max_results

    async def search_all(
        self, original_query: str, sources: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Search all selected sources in parallel.

        Args:
            original_query: The original user query
            sources: List of source configurations from SourceSelector

        Returns:
            Combined list of search results from all sources
        """
        tasks = []
        for source in sources:
            search_query = source.get("search_query", original_query)
            source_id = source["id"]

            if source_id == "duckduckgo_web":
                tasks.append(self._search_duckduckgo_web(search_query, source["name"]))
            elif source_id == "duckduckgo_news":
                tasks.append(self._search_duckduckgo_news(search_query, source["name"]))
            elif source_id == "wikipedia":
                tasks.append(self._search_wikipedia(search_query, source["name"]))
            elif source_id == "arxiv":
                tasks.append(self._search_arxiv(search_query, source["name"]))
            elif source_id == "github":
                tasks.append(self._search_github(search_query, source["name"]))
            elif source_id == "stackexchange":
                tasks.append(self._search_stackexchange(search_query, source["name"]))

        results_lists = await asyncio.gather(*tasks, return_exceptions=True)

        all_results = []
        for result in results_lists:
            if isinstance(result, Exception):
                print(f"   Warning: A search source failed: {result}")
                continue
            if isinstance(result, list):
                all_results.extend(result)

        return all_results

    async def _search_duckduckgo_web(
        self, query: str, source_name: str
    ) -> List[Dict[str, Any]]:
        """Search DuckDuckGo web."""
        try:
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None, self._ddg_web_sync, query
            )
            return [
                {
                    "title": r.get("title", ""),
                    "url": r.get("href", r.get("link", "")),
                    "snippet": r.get("body", r.get("snippet", "")),
                    "source": source_name,
                    "source_type": "web_search",
                }
                for r in results[:self.max_results]
            ]
        except Exception as e:
            print(f"   DuckDuckGo web search error: {e}")
            return []

    def _ddg_web_sync(self, query: str) -> list:
        """Synchronous DuckDuckGo web search."""
        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=self.max_results))

    async def _search_duckduckgo_news(
        self, query: str, source_name: str
    ) -> List[Dict[str, Any]]:
        """Search DuckDuckGo news."""
        try:
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None, self._ddg_news_sync, query
            )
            return [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", r.get("link", "")),
                    "snippet": r.get("body", r.get("excerpt", "")),
                    "source": source_name,
                    "source_type": "news",
                    "date": r.get("date", ""),
                }
                for r in results[:self.max_results]
            ]
        except Exception as e:
            print(f"   DuckDuckGo news search error: {e}")
            return []

    def _ddg_news_sync(self, query: str) -> list:
        """Synchronous DuckDuckGo news search."""
        with DDGS() as ddgs:
            return list(ddgs.news(query, max_results=self.max_results))

    async def _search_wikipedia(
        self, query: str, source_name: str
    ) -> List[Dict[str, Any]]:
        """Search Wikipedia via its API."""
        try:
            url = "https://en.wikipedia.org/w/api.php"
            params = {
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": self.max_results,
                "format": "json",
                "utf8": 1,
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    if resp.status != 200:
                        return []
                    data = await resp.json()

            search_results = data.get("query", {}).get("search", [])
            results = []
            for r in search_results:
                title = r.get("title", "")
                page_url = f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}"
                snippet = r.get("snippet", "")
                # Remove HTML tags from snippet
                import re
                snippet = re.sub(r"<[^>]+>", "", snippet)
                results.append(
                    {
                        "title": title,
                        "url": page_url,
                        "snippet": snippet,
                        "source": source_name,
                        "source_type": "encyclopedia",
                    }
                )
            return results
        except Exception as e:
            print(f"   Wikipedia search error: {e}")
            return []

    async def _search_arxiv(
        self, query: str, source_name: str
    ) -> List[Dict[str, Any]]:
        """Search ArXiv via its API."""
        try:
            url = "http://export.arxiv.org/api/query"
            params = {
                "search_query": f"all:{query}",
                "start": 0,
                "max_results": self.max_results,
                "sortBy": "relevance",
                "sortOrder": "descending",
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    if resp.status != 200:
                        return []
                    text = await resp.text()

            # Parse XML response
            import xml.etree.ElementTree as ET
            root = ET.fromstring(text)
            ns = {"atom": "http://www.w3.org/2005/Atom"}

            results = []
            for entry in root.findall("atom:entry", ns):
                title = entry.find("atom:title", ns)
                summary = entry.find("atom:summary", ns)
                link = entry.find("atom:id", ns)
                published = entry.find("atom:published", ns)

                results.append(
                    {
                        "title": title.text.strip().replace("\n", " ") if title is not None else "",
                        "url": link.text.strip() if link is not None else "",
                        "snippet": (summary.text.strip().replace("\n", " ")[:500] if summary is not None else ""),
                        "source": source_name,
                        "source_type": "academic",
                        "date": published.text.strip() if published is not None else "",
                    }
                )
            return results
        except Exception as e:
            print(f"   ArXiv search error: {e}")
            return []

    async def _search_github(
        self, query: str, source_name: str
    ) -> List[Dict[str, Any]]:
        """Search GitHub repositories."""
        try:
            url = "https://api.github.com/search/repositories"
            params = {
                "q": query,
                "sort": "stars",
                "order": "desc",
                "per_page": self.max_results,
            }
            headers = {"Accept": "application/vnd.github.v3+json"}

            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url, params=params, headers=headers, timeout=aiohttp.ClientTimeout(total=15)
                ) as resp:
                    if resp.status != 200:
                        return []
                    data = await resp.json()

            results = []
            for item in data.get("items", [])[:self.max_results]:
                results.append(
                    {
                        "title": item.get("full_name", ""),
                        "url": item.get("html_url", ""),
                        "snippet": item.get("description", "") or "",
                        "source": source_name,
                        "source_type": "code",
                        "stars": item.get("stargazers_count", 0),
                        "language": item.get("language", ""),
                    }
                )
            return results
        except Exception as e:
            print(f"   GitHub search error: {e}")
            return []

    async def _search_stackexchange(
        self, query: str, source_name: str
    ) -> List[Dict[str, Any]]:
        """Search StackExchange/StackOverflow."""
        try:
            url = "https://api.stackexchange.com/2.3/search/advanced"
            params = {
                "order": "desc",
                "sort": "relevance",
                "q": query,
                "site": "stackoverflow",
                "pagesize": self.max_results,
                "filter": "default",
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    if resp.status != 200:
                        return []
                    data = await resp.json()

            results = []
            for item in data.get("items", [])[:self.max_results]:
                import html
                title = html.unescape(item.get("title", ""))
                results.append(
                    {
                        "title": title,
                        "url": item.get("link", ""),
                        "snippet": f"Score: {item.get('score', 0)} | "
                                   f"Answers: {item.get('answer_count', 0)} | "
                                   f"Tags: {', '.join(item.get('tags', []))}",
                        "source": source_name,
                        "source_type": "qa",
                    }
                )
            return results
        except Exception as e:
            print(f"   StackExchange search error: {e}")
            return []