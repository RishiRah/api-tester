from __future__ import annotations

from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
from rich.text import Text

from .assertions import AssertionFailure

console = Console()


def print_suite_header(name: str, base_url: str, step_count: int) -> None:
    content = Text()
    content.append(name, style="bold white")
    content.append(f"\nBase URL: ", style="dim")
    content.append(base_url, style="cyan")
    content.append(f"  Steps: {step_count}", style="dim")
    console.print(Panel(content, title="[bold blue]API Test Suite", expand=False))
    console.print()


def print_step_header(index: int, total: int, name: str, method: str, url: str) -> None:
    method_style = {
        "GET": "green",
        "POST": "yellow",
        "PUT": "blue",
        "PATCH": "magenta",
        "DELETE": "red",
    }.get(method.upper(), "white")
    console.print(
        f"[dim]Step {index}/{total}:[/dim] [bold]{name}[/bold]  "
        f"[{method_style}]{method}[/{method_style}] [cyan]{url}[/cyan]"
    )


def print_step_pass(status: int, elapsed_ms: float, captured: Dict[str, Any]) -> None:
    console.print(f"  [bold green]PASS[/bold green]  HTTP {status}  {elapsed_ms:.0f}ms")
    for var, value in captured.items():
        display = str(value)
        if len(display) > 60:
            display = display[:57] + "..."
        console.print(f"  [dim]captured[/dim] [yellow]{var}[/yellow] = {display}")


def print_step_fail(name: str, status: int, elapsed_ms: float, failures: List[AssertionFailure]) -> None:
    console.print(
        f"  [bold red]FAIL[/bold red]  HTTP {status}  {elapsed_ms:.0f}ms  [bold]{name}[/bold]"
    )
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold dim", padding=(0, 2))
    table.add_column("Path")
    table.add_column("Type")
    table.add_column("Expected")
    table.add_column("Actual")
    for f in failures:
        table.add_row(
            Text(f.path, style="cyan"),
            Text(f.type, style="dim"),
            Text(f.expected, style="green"),
            Text(f.actual, style="red"),
        )
    console.print(table)


def print_step_error(name: str, error: Exception) -> None:
    console.print(f"  [bold red]ERROR[/bold red]  [bold]{name}[/bold]: {error}")


def print_step_skipped(name: str) -> None:
    console.print(f"  [dim]SKIP  {name}[/dim]")


def print_suite_summary(passed: int, failed: int, skipped: int, errors: int) -> None:
    console.print()
    total = passed + failed + skipped + errors
    content = Text()
    if failed == 0 and errors == 0:
        content.append("All tests passed\n", style="bold green")
    else:
        content.append(f"{failed + errors} FAILED\n", style="bold red")
    content.append(f"Passed: {passed}  Failed: {failed}", style="white")
    if skipped:
        content.append(f"  Skipped: {skipped}", style="dim")
    if errors:
        content.append(f"  Errors: {errors}", style="red")
    console.print(Panel(content, title="[bold]Results", expand=False))
