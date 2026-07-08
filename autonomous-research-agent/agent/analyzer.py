"""
Content Analyzer - Deduplicates, filters, and extracts key information.

Uses the LLM to analyze gathered content, remove duplicates and
irrelevant information, and extract the most important findings.
"""

import json
from typing import Any, Dict, List, Optional

from openai import OpenAI


class ContentAnalyzer:
    """Analyzes and processes gathered research content."""

    def __init__(self, client: OpenAI, model: str, temperature: float):
        self.client = client
        self.model = model
        self.temperature = temperature

    def analyze(
        self,
        query: str,
        results: List[Dict[str, Any]],
        past_context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Analyze gathered content: deduplicate, filter relevance, extract key info.

        Args:
            query: Original user query
            results: List of enriched search results with content
            past_context: Optional context from previous related searches

        Returns:
            Dictionary with analyzed, deduplicated, and filtered content
        """
        if not results:
            return {"relevant_items": [], "analysis_notes": "No results to analyze."}

        # Prepare content for LLM analysis
        items_text = self._prepare_items_text(results)

        past_context_section = ""
        if past_context:
            past_context_section = f"""
Previous related research context (use to avoid repeating known information):
{past_context}
"""

        prompt = f"""You are a research analyst. Analyze the following gathered information for the research query: "{query}"

{past_context_section}

Gathered information from multiple sources:
{items_text}

Your tasks:
1. RELEVANCE: Rate each item's relevance to the query (high/medium/low). Remove items with low relevance.
2. DEDUPLICATION: Identify duplicate or near-duplicate information. Keep only the most comprehensive version.
3. KEY FACTS: Extract the most important facts, data points, and findings from each relevant item.
4. CONFLICTS: Note any conflicting information between sources.
5. GAPS: Identify any notable gaps in the information gathered.

Respond with a JSON object in this exact format:
{{
  "relevant_items": [
    {{
      "index": 0,
      "title": "item title",
      "url": "source url",
      "source": "source name",
      "relevance": "high",
      "key_facts": ["fact 1", "fact 2"],
      "unique_contribution": "what unique info this source provides"
    }}
  ],
  "duplicate_groups": ["description of duplicates found"],
  "conflicts": ["any conflicting information"],
  "gaps": ["notable gaps in coverage"],
  "analysis_notes": "overall analysis summary"
}}"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=self.temperature,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a meticulous research analyst. Respond only with valid JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content.strip()
            analysis = json.loads(content)

            # Enrich the analysis with original content
            for item in analysis.get("relevant_items", []):
                idx = item.get("index", -1)
                if 0 <= idx < len(results):
                    item["content"] = results[idx].get("content", "")
                    if not item.get("url"):
                        item["url"] = results[idx].get("url", "")
                    if not item.get("source"):
                        item["source"] = results[idx].get("source", "")

            return analysis

        except Exception as e:
            # Fallback: return all results as relevant
            print(f"   Analysis fallback: {e}")
            return {
                "relevant_items": [
                    {
                        "index": i,
                        "title": r.get("title", ""),
                        "url": r.get("url", ""),
                        "source": r.get("source", ""),
                        "relevance": "medium",
                        "key_facts": [r.get("snippet", "")],
                        "content": r.get("content", ""),
                        "unique_contribution": "",
                    }
                    for i, r in enumerate(results)
                ],
                "analysis_notes": "Fallback: returned all results without filtering.",
            }

    def _prepare_items_text(self, results: List[Dict[str, Any]]) -> str:
        """
        Format results into a text block for LLM analysis.

        Truncates individual items to keep within token limits.
        """
        items = []
        for i, r in enumerate(results):
            content = r.get("content", r.get("snippet", ""))
            # Truncate long content
            if len(content) > 1500:
                content = content[:1500] + "..."

            item_text = (
                f"[Item {i}]\n"
                f"Title: {r.get('title', 'N/A')}\n"
                f"Source: {r.get('source', 'N/A')}\n"
                f"URL: {r.get('url', 'N/A')}\n"
                f"Content: {content}\n"
            )
            items.append(item_text)

        return "\n---\n".join(items)