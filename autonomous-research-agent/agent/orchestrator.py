"""
Research Orchestrator - Coordinates the entire research pipeline.
"""

import asyncio
import os
import time
from typing import Any, Dict, Optional

from openai import OpenAI

from agent.source_selector import SourceSelector
from agent.searcher import ParallelSearcher
from agent.scraper import ContentScraper
from agent.analyzer import ContentAnalyzer
from agent.summarizer import Summarizer
from agent.memory import SearchMemory


class ResearchOrchestrator:
    """Orchestrates the autonomous research pipeline."""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.model = os.getenv("MODEL_NAME", "llama-3.3-70b-versatile")
        self.temperature = float(os.getenv("TEMPERATURE", "0.3"))
        self.max_sources = int(os.getenv("MAX_SOURCES", "5"))
        self.max_results = int(os.getenv("MAX_RESULTS_PER_SOURCE", "5"))

        # Groq API configuration
        base_url = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        
        self.source_selector = SourceSelector(self.client, self.model, self.temperature)
        self.searcher = ParallelSearcher(max_results=self.max_results)
        self.scraper = ContentScraper()
        self.analyzer = ContentAnalyzer(self.client, self.model, self.temperature)
        self.summarizer = Summarizer(self.client, self.model, self.temperature)
        self.memory = SearchMemory()

    async def research(self, query: str) -> Dict[str, Any]:
        """Execute the full research pipeline for a given query."""
        start_time = time.time()

        try:
            past_context = self.memory.get_relevant_context(query)

            print("🔍 Selecting optimal sources...")
            selected_sources = self.source_selector.select_sources(
                query, max_sources=self.max_sources
            )
            print(f"   Selected sources: {[s['name'] for s in selected_sources]}")

            print("🌐 Searching across sources in parallel...")
            search_results = await self.searcher.search_all(
                query, selected_sources
            )
            print(f"   Found {len(search_results)} raw results")

            if not search_results:
                return {
                    "error": "No results found from any source. Please try a different query.",
                    "summary": "",
                    "metadata": {
                        "sources_searched": len(selected_sources),
                        "results_gathered": 0,
                        "time_taken": round(time.time() - start_time, 2),
                    },
                }

            print("📄 Extracting content from results...")
            enriched_results = await self.scraper.scrape_all(search_results)
            print(f"   Extracted content from {len(enriched_results)} results")

            print("🧠 Analyzing and deduplicating content...")
            analyzed_content = self.analyzer.analyze(
                query, enriched_results, past_context
            )
            print(f"   Retained {len(analyzed_content['relevant_items'])} relevant items")

            print("📝 Generating structured summary...")
            summary = self.summarizer.generate_summary(
                query, analyzed_content, past_context
            )

            elapsed = round(time.time() - start_time, 2)

            self.memory.store_search(
                query=query,
                sources=[s["name"] for s in selected_sources],
                result_count=len(enriched_results),
                summary_preview=summary[:500] if summary else "",
            )

            print(f"✅ Research complete in {elapsed}s")

            return {
                "summary": summary,
                "metadata": {
                    "sources_searched": len(selected_sources),
                    "source_names": [s["name"] for s in selected_sources],
                    "results_gathered": len(enriched_results),
                    "relevant_results": len(analyzed_content["relevant_items"]),
                    "time_taken": elapsed,
                },
                "raw_results": enriched_results,
            }

        except Exception as e:
            elapsed = round(time.time() - start_time, 2)
            return {
                "error": f"Research failed: {str(e)}",
                "summary": "",
                "metadata": {"time_taken": elapsed},
            }