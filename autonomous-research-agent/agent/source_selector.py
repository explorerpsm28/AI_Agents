"""
Source Selector - LLM-driven autonomous source selection.

The LLM analyzes the user's query and determines which external data sources
are most appropriate to search for relevant information.
"""

import json
from typing import Any, Dict, List

from openai import OpenAI


AVAILABLE_SOURCES = [
    {
        "id": "duckduckgo_web",
        "name": "DuckDuckGo Web Search",
        "description": "General web search engine. Good for broad topics, current events, tutorials, and general information.",
        "type": "web_search",
    },
    {
        "id": "duckduckgo_news",
        "name": "DuckDuckGo News",
        "description": "News search. Best for recent events, breaking news, industry updates, and current affairs.",
        "type": "news_search",
    },
    {
        "id": "wikipedia",
        "name": "Wikipedia",
        "description": "Encyclopedia. Best for established topics, historical information, scientific concepts, biographies, and factual overviews.",
        "type": "encyclopedia",
    },
    {
        "id": "arxiv",
        "name": "ArXiv",
        "description": "Academic paper repository. Best for scientific research, machine learning, physics, mathematics, and computer science papers.",
        "type": "academic",
    },
    {
        "id": "github",
        "name": "GitHub",
        "description": "Code repository search. Best for software projects, code examples, developer tools, libraries, and technical implementations.",
        "type": "code",
    },
    {
        "id": "stackexchange",
        "name": "StackExchange",
        "description": "Q&A community. Best for technical questions, programming problems, system administration, and troubleshooting.",
        "type": "qa",
    },
]


class SourceSelector:
    """Uses the LLM to autonomously select the best sources for a query."""

    def __init__(self, client: OpenAI, model: str, temperature: float):
        self.client = client
        self.model = model
        self.temperature = temperature

    def select_sources(
        self, query: str, max_sources: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Have the LLM analyze the query and select the most appropriate sources.

        Args:
            query: The user's research query
            max_sources: Maximum number of sources to select

        Returns:
            List of selected source configurations
        """
        sources_description = json.dumps(AVAILABLE_SOURCES, indent=2)

        prompt = f"""You are an expert research strategist. Given a user's research query, analyze it and select the most appropriate data sources to search for relevant information.

Available sources:
{sources_description}

User's research query: "{query}"

Instructions:
1. Analyze what type of information the query requires.
2. Select the most relevant sources (up to {max_sources}).
3. For each source, provide a tailored search query that will yield the best results from that specific source.
4. Order sources by expected relevance (most relevant first).

Respond with a JSON array of objects, each containing:
- "id": the source id from the available sources
- "name": the source name
- "search_query": an optimized search query for that specific source
- "reasoning": brief explanation of why this source was selected

Respond ONLY with the JSON array, no other text. Example format:
[
  {{"id": "duckduckgo_web", "name": "DuckDuckGo Web Search", "search_query": "optimized query here", "reasoning": "why selected"}}
]"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=self.temperature,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a research strategist that selects optimal data sources. Always respond with valid JSON only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content.strip()
            parsed = json.loads(content)

            # Handle both {"sources": [...]} and direct [...] formats
            if isinstance(parsed, dict):
                sources = parsed.get("sources", parsed.get("results", []))
                if not isinstance(sources, list):
                    # Try to find any list value in the dict
                    for v in parsed.values():
                        if isinstance(v, list):
                            sources = v
                            break
                    else:
                        sources = []
            elif isinstance(parsed, list):
                sources = parsed
            else:
                sources = []

            # Validate and enrich selected sources
            validated = []
            available_ids = {s["id"] for s in AVAILABLE_SOURCES}
            for source in sources[:max_sources]:
                if source.get("id") in available_ids:
                    # Merge with full source info
                    full_source = next(
                        s for s in AVAILABLE_SOURCES if s["id"] == source["id"]
                    )
                    validated.append(
                        {
                            **full_source,
                            "search_query": source.get("search_query", query),
                            "reasoning": source.get("reasoning", ""),
                        }
                    )

            if not validated:
                # Fallback: use web search and news
                validated = [
                    {
                        **AVAILABLE_SOURCES[0],
                        "search_query": query,
                        "reasoning": "Fallback to general web search",
                    },
                    {
                        **AVAILABLE_SOURCES[1],
                        "search_query": query,
                        "reasoning": "Fallback to news search",
                    },
                ]

            return validated

        except Exception as e:
            # Fallback to default sources
            print(f"   Warning: Source selection fallback due to: {e}")
            return [
                {
                    **AVAILABLE_SOURCES[0],
                    "search_query": query,
                    "reasoning": "Default fallback to web search",
                },
                {
                    **AVAILABLE_SOURCES[2],
                    "search_query": query,
                    "reasoning": "Default fallback to Wikipedia",
                },
            ]