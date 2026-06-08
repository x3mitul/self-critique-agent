"""CLI interface for the self-critique code generation pipeline."""

import argparse
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from orchestrator import run_pipeline

console = Console()

def print_header():
    console.print()
    console.print(
        Panel.fit(
            "[bold cyan]Self-Critique Code Generator[/bold cyan]\n"
            "[dim]Generate | Execute | Critique | Revise[/dim]",
            border_style="cyan",
        )
    )
    console.print()

def main():
    parser = argparse.ArgumentParser(
        description="Iterative code generation and review pipeline",
    )
    parser.add_argument(
        "--problem", "-p",
        required=True,
        help="The coding problem to solve",
    )
    parser.add_argument(
        "--rounds", "-r",
        type=int,
        default=None,
        help="Maximum revision rounds",
    )

    args = parser.parse_args()

    print_header()
    console.print(f"[bold]Problem:[/bold] {args.problem}\n")

    try:
        # Execute the pipeline
        result = run_pipeline(args.problem, args.rounds)
        
        console.print(Panel("[bold green]Execution Complete[/bold green]", border_style="green"))
        
        console.print("\n[bold]Summary:[/bold]")
        console.print(Markdown(str(result.get("summary", ""))))
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Pipeline interrupted by user.[/yellow]\n")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[red]Pipeline error: {e}[/red]\n")
        sys.exit(1)

if __name__ == "__main__":
    main()

