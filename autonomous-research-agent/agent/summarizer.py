"""
Summarizer - Generates structured research summaries.

Takes analyzed content and generates a comprehensive, well-structured
summary with key points, findings, references, and actionable insights.
"""

from typing import Any, Dict, Optional

from openai import OpenAI


class Summarizer:
    """Generates structured research summaries from analyzed content."""

    def __init__(self, client: OpenAI, model: str, temperature: float):
        self.client = client
        self.model = model
        self.temperature = temperature

    def generate_summary(
        self,
        query: str,
        analyzed_content: Dict[str, Any],
        past_context: Optional[str] = None,
    ) -> str:
        """
        Generate a well-structured research summary.

        Args:
            query: Original user query
            analyzed_content: Output from ContentAnalyzer
            past_context: Optional context from previous searches

        Returns:
            Formatted Markdown summary string
        """
        # Prepare the content for summarization
        relevant_items = analyzed_content.get("relevant_items", [])
        conflicts = analyzed_content.get("conflicts", [])
        gaps = analyzed_content.get("gaps", [])
        analysis_notes = analyzed_content.get("analysis_notes", "")

        items_text = self._format_items(relevant_items)
        conflicts_text = "\n".join(f"- {c}" for c in conflicts) if conflicts else "None identified"
        gaps_text = "\n".join(f"- {g}" for g in gaps) if gaps else "None identified"

        past_section = ""
        if past_context:
            past_section = f"""
Previous related research (for context and to avoid repetition):
{past_context}
"""

        prompt = f"""You are an expert research synthesizer. Generate a comprehensive, well-structured research summary based on the analyzed information below.

Research Query: "{query}"

{past_section}

Analyzed Information:
{items_text}

Identified Conflicts: {conflicts_text}
Information Gaps: {gaps_text}
Analysis Notes: {analysis_notes}

Generate a detailed Markdown-formatted research summary with the following sections:

# Research Summary: [Descriptive Title Based on Query]

## Executive Overview
A 2-3 sentence high-level overview of the findings.

## Key Points
Bullet-pointed list of the most important discoveries and findings. Each point should be substantive and informative.

## Detailed Findings
Organized sub-sections covering the main themes/aspects discovered. Use headers (###) to organize by topic. Provide specific details, data, and examples where available.

## Analysis & Insights
Your analytical interpretation of the findings:
- Patterns observed
- Significance of the findings
- Connections between different pieces of information

## Actionable Insights
Specific, practical recommendations or next steps based on the research findings. These should be concrete and implementable.

## Conflicting Information
Note any contradictions or disagreements found between sources (if applicable).

## Information Gaps
Areas where more research would be beneficial.

## References & Sources
Numbered list of all sources used, with titles and URLs.

---

Important:
- Be thorough but concise
- Use specific details and data from the sources
- Don't fabricate information not present in the sources
- Make the summary self-contained and readable
- Use proper Markdown formatting"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=self.temperature,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert research synthesizer who creates "
                            "comprehensive, well-organized research summaries. "
                            "Your summaries are thorough, accurate, and actionable."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
            )

            summary = response.choices[0].message.content.strip()
            return summary

        except Exception as e:
            # Generate a basic fallback summary
            return self._fallback_summary(query, relevant_items, str(e))

    def _format_items(self, items: list) -> str:
        """Format analyzed items for the summarization prompt."""
        if not items:
            return "No relevant items found."

        texts = []
        for i, item in enumerate(items, 1):
            key_facts = item.get("key_facts", [])
            facts_text = "\n".join(f"  - {f}" for f in key_facts) if key_facts else "  No specific facts extracted"
            content = item.get("content", "")
            if len(content) > 1000:
                content = content[:1000] + "..."

            text = (
                f"Source {i}: {item.get('title', 'N/A')}\n"
                f"  URL: {item.get('url', 'N/A')}\n"
                f"  From: {item.get('source', 'N/A')}\n"
                f"  Relevance: {item.get('relevance', 'N/A')}\n"
                f"  Key Facts:\n{facts_text}\n"
                f"  Unique Contribution: {item.get('unique_contribution', 'N/A')}\n"
                f"  Content Excerpt: {content}\n"
            )
            texts.append(text)

        return "\n---\n".join(texts)

    def _fallback_summary(
        self, query: str, items: list, error: str
    ) -> str:
        """Generate a basic summary when LLM fails."""
        sections = [
            f"# Research Summary: {query}\n",
            "## Executive Overview",
            f"Research was conducted on the topic: {query}\n",
            "## Key Points",
        ]

        for item in items:
            title = item.get("title", "Unknown")
            facts = item.get("key_facts", [])
            for fact in facts:
                sections.append(f"- **{title}**: {fact}")

        sections.extend([
            "\n## References",
        ])

        for i, item in enumerate(items, 1):
            sections.append(
                f"{i}. [{item.get('title', 'Unknown')}]({item.get('url', '#')})"
            )

        sections.append(
            f"\n---\n*Note: Summary generated using fallback method due to: {error}*"
        )

        return "\n".join(sections)