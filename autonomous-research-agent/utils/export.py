"""
Export Utilities - Export summaries to Markdown and PDF formats.
"""

import os
import re
from datetime import datetime


def export_summary(
    summary: str,
    query: str,
    format_type: str = "markdown",
    output_dir: str = "outputs",
) -> str:
    """
    Export a research summary to file.

    Args:
        summary: The Markdown-formatted summary text
        query: The original research query
        format_type: 'markdown' or 'pdf'
        output_dir: Directory to save the output

    Returns:
        Path to the exported file
    """
    os.makedirs(output_dir, exist_ok=True)

    # Create a safe filename from the query
    safe_name = re.sub(r"[^\w\s-]", "", query)[:50].strip()
    safe_name = re.sub(r"\s+", "_", safe_name)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = f"research_{safe_name}_{timestamp}"

    if format_type == "markdown":
        return _export_markdown(summary, output_dir, base_name)
    elif format_type == "pdf":
        return _export_pdf(summary, query, output_dir, base_name)
    else:
        raise ValueError(f"Unsupported format: {format_type}")


def _export_markdown(summary: str, output_dir: str, base_name: str) -> str:
    """Export summary as Markdown file."""
    filepath = os.path.join(output_dir, f"{base_name}.md")
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(summary)
    return filepath


def _export_pdf(
    summary: str, query: str, output_dir: str, base_name: str
) -> str:
    """Export summary as PDF file."""
    from fpdf import FPDF

    class ResearchPDF(FPDF):
        def header(self):
            self.set_font("Helvetica", "B", 10)
            self.set_text_color(100, 100, 100)
            self.cell(0, 8, "Autonomous Research Agent - Research Report", 0, 1, "C")
            self.line(10, self.get_y(), 200, self.get_y())
            self.ln(5)

        def footer(self):
            self.set_y(-15)
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(128, 128, 128)
            self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", 0, 0, "C")

    pdf = ResearchPDF()
    pdf.alias_nb_pages()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=20)

    # Parse and render markdown content
    lines = summary.split("\n")

    for line in lines:
        line = line.rstrip()

        if line.startswith("# "):
            pdf.set_font("Helvetica", "B", 18)
            pdf.set_text_color(0, 51, 102)
            text = line[2:].strip()
            # Remove markdown bold markers for PDF
            text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
            pdf.multi_cell(0, 10, text)
            pdf.ln(3)

        elif line.startswith("## "):
            pdf.set_font("Helvetica", "B", 14)
            pdf.set_text_color(0, 76, 153)
            text = line[3:].strip()
            text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
            pdf.ln(3)
            pdf.multi_cell(0, 8, text)
            pdf.ln(2)

        elif line.startswith("### "):
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_text_color(51, 51, 51)
            text = line[4:].strip()
            text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
            pdf.ln(2)
            pdf.multi_cell(0, 7, text)
            pdf.ln(1)

        elif line.startswith("- ") or line.startswith("* "):
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(0, 0, 0)
            text = line[2:].strip()
            text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
            text = re.sub(r"\[(.*?)\]\((.*?)\)", r"\1 (\2)", text)
            # Encode to latin-1 safe
            text = text.encode("latin-1", "replace").decode("latin-1")
            pdf.cell(5)
            pdf.multi_cell(0, 6, f"  • {text}")

        elif line.startswith("---"):
            pdf.ln(3)
            y = pdf.get_y()
            pdf.line(10, y, 200, y)
            pdf.ln(3)

        elif line.strip() == "":
            pdf.ln(3)

        else:
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(0, 0, 0)
            text = line.strip()
            text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
            text = re.sub(r"\[(.*?)\]\((.*?)\)", r"\1 (\2)", text)
            text = text.encode("latin-1", "replace").decode("latin-1")
            if text:
                pdf.multi_cell(0, 6, text)

    filepath = os.path.join(output_dir, f"{base_name}.pdf")
    pdf.output(filepath)
    return filepath