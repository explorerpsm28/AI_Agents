"""
Search Memory - Persistent storage for previous searches.

Stores past research queries and summaries for context and retrieval.
"""

import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional


MEMORY_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "search_history.json",
)


class SearchMemory:
    """Manages persistent storage of previous searches."""

    def __init__(self, filepath: str = None):
        self.filepath = filepath or MEMORY_FILE
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        """Create the memory file and directory if they don't exist."""
        os.makedirs(os.path.dirname(self.filepath), exist_ok=True)
        if not os.path.exists(self.filepath):
            with open(self.filepath, "w") as f:
                json.dump([], f)

    def _load(self) -> List[Dict[str, Any]]:
        """Load search history from file."""
        try:
            with open(self.filepath, "r") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
                return []
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _save(self, data: List[Dict[str, Any]]):
        """Save search history to file."""
        with open(self.filepath, "w") as f:
            json.dump(data, f, indent=2, default=str)

    def store_search(
        self,
        query: str,
        sources: List[str],
        result_count: int,
        summary_preview: str,
    ):
        """
        Store a completed search in memory.

        Args:
            query: The research query
            sources: List of source names used
            result_count: Number of results gathered
            summary_preview: Preview of the generated summary
        """
        history = self._load()

        entry = {
            "timestamp": datetime.now().isoformat(),
            "query": query,
            "sources": sources,
            "source_count": len(sources),
            "result_count": result_count,
            "summary_preview": summary_preview,
        }

        history.append(entry)

        # Keep last 100 searches
        if len(history) > 100:
            history = history[-100:]

        self._save(history)

    def get_all_searches(self) -> List[Dict[str, Any]]:
        """Get all past searches."""
        return self._load()

    def get_relevant_context(self, query: str) -> Optional[str]:
        """
        Find relevant past research for context.

        Uses keyword overlap to find related past searches.

        Args:
            query: Current research query

        Returns:
            String with relevant past context, or None
        """
        history = self._load()
        if not history:
            return None

        query_words = set(query.lower().split())

        scored = []
        for entry in history:
            past_query_words = set(entry.get("query", "").lower().split())
            overlap = len(query_words & past_query_words)
            if overlap > 0:
                # Normalize by the smaller set size
                score = overlap / max(min(len(query_words), len(past_query_words)), 1)
                scored.append((score, entry))

        scored.sort(key=lambda x: x[0], reverse=True)

        # Return context from top related searches (score > 0.3)
        relevant = [entry for score, entry in scored if score > 0.3]

        if not relevant:
            return None

        context_parts = []
        for entry in relevant[:3]:
            context_parts.append(
                f"Previous query: {entry.get('query', 'N/A')}\n"
                f"Date: {entry.get('timestamp', 'N/A')}\n"
                f"Summary: {entry.get('summary_preview', 'N/A')}\n"
            )

        return "\n---\n".join(context_parts)