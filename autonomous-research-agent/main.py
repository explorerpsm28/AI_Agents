
import argparse
import asyncio
import json
import os
import sys
from datetime import datetime

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

from agent.orchestrator import ResearchOrchestrator
from agent.memory import SearchMemory

load_dotenv()

console = Console()


def check_api_key():
    """Verify that the OpenAI API key is configured."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your-openai-api-key-here":
        console.print(
            "[bold red]Error:[/bold red] OPENAI_API_KEY is not set. "
            "Please copy .env.example to .env and add your API key."
        )
        sys.exit(1)
    return api_key


def display_history(memory: SearchMemory):
    """Display previous search history."""
    history = memory.get_all_searches()
    if not history:
        console.print("[yellow]No previous searches found.[/yellow]")
        return

    console.print(Panel("[bold]Search History[/bold]", style="blue"))
    for i, entry in enumerate(history, 1):
        console.print(
            f"  [cyan]{i}.[/cyan] [{entry.get('timestamp', 'N/A')}] "
            f"[bold]{entry.get('query', 'N/A')}[/bold]"
        )
        console.print(
            f"     Sources: {entry.get('source_count', 'N/A')} | "
            f"Results: {entry.get('result_count', 'N/A')}"
        )
        console.print()


async def run_research(query: str, orchestrator: ResearchOrchestrator, export_format: str = None):
    """Execute a research query and display results."""
    console.print(Panel(f"[bold]Researching:[/bold] {query}", style="green"))
    console.print()

    result = await orchestrator.research(query)

    if result.get("error"):
        console.print(f"[bold red]Error:[/bold red] {result['error']}")
        return

    # Display the summary
    summary_text = result.get("summary", "No summary generated.")
    console.print(Panel("[bold]Research Summary[/bold]", style="blue"))
    try:
        md = Markdown(summary_text)
        console.print(md)
    except Exception:
        console.print(summary_text)

    console.print()

    # Export if requested
    if export_format:
        from utils.export import export_summary

        output_path = export_summary(
            summary=summary_text,
            query=query,
            format_type=export_format,
            output_dir="outputs",
        )
        console.print(
            f"[green]Summary exported to:[/green] [bold]{output_path}[/bold]"
        )
        console.print()

    # Show metadata
    meta = result.get("metadata", {})
    console.print(
        f"[dim]Sources searched: {meta.get('sources_searched', 'N/A')} | "
        f"Results gathered: {meta.get('results_gathered', 'N/A')} | "
        f"Time taken: {meta.get('time_taken', 'N/A')}s[/dim]"
    )


async def interactive_mode(orchestrator: ResearchOrchestrator):
    """Run the agent in interactive mode."""
    console.print(
        Panel(
            "[bold]Autonomous Research Agent[/bold]\n"
            "Enter a research topic or question. Type 'quit' to exit.\n"
            "Type 'history' to view past searches.\n"
            "Type 'export md' or 'export pdf' before your query to export results.",
            style="blue",
        )
    )

    memory = SearchMemory()

    while True:
        console.print()
        user_input = Prompt.ask("[bold cyan]Research Query[/bold cyan]")
        user_input = user_input.strip()

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "q"):
            console.print("[yellow]Goodbye![/yellow]")
            break

        if user_input.lower() == "history":
            display_history(memory)
            continue

        # Check for export prefix
        export_format = None
        if user_input.lower().startswith("export md "):
            export_format = "markdown"
            user_input = user_input[10:].strip()
        elif user_input.lower().startswith("export pdf "):
            export_format = "pdf"
            user_input = user_input[11:].strip()

        await run_research(user_input, orchestrator, export_format)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Autonomous Research Agent - AI-powered research assistant"
    )
    parser.add_argument(
        "--query", "-q", type=str, help="Research query to execute"
    )
    parser.add_argument(
        "--export",
        "-e",
        type=str,
        choices=["markdown", "md", "pdf"],
        help="Export format (markdown or pdf)",
    )
    parser.add_argument(
        "--history", action="store_true", help="Show search history"
    )

    args = parser.parse_args()

    api_key = check_api_key()

    if args.history:
        memory = SearchMemory()
        display_history(memory)
        return

    orchestrator = ResearchOrchestrator(api_key=api_key)

    if args.query:
        export_fmt = args.export
        if export_fmt == "md":
            export_fmt = "markdown"
        asyncio.run(run_research(args.query, orchestrator, export_fmt))
    else:
        asyncio.run(interactive_mode(orchestrator))


if __name__ == "__main__":
    main()