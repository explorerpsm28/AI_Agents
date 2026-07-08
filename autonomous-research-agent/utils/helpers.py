"""
Helper Utilities - Common utility functions.
"""

import re
from typing import List


def clean_text(text: str) -> str:
    """Remove excessive whitespace and clean text."""
    text = re.sub(r"\s+", " ", text)
    text = text.strip()
    return text


def truncate_text(text: str, max_length: int = 1000) -> str:
    """Truncate text to max_length with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."


def extract_urls(text: str) -> List[str]:
    """Extract URLs from text."""
    url_pattern = re.compile(
        r"https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+"
        r"(?:/[-\w%@.~+]*)*(?:\?[-\w%@.~+=&]*)?(?:#[-\w]*)?"
    )
    return url_pattern.findall(text)