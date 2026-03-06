from __future__ import annotations

import sys
from typing import Tuple

import click

from .exceptions import ApiTesterError, LoadError
from .loader import load_suite
from .runner import run_suite
from . import reporter


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.argument("suites", nargs=-1, required=True, metavar="SUITE.yaml...")
@click.option(
    "--var",
    multiple=True,
    metavar="KEY=VALUE",
    help="Override or inject a variable (can be repeated).",
)
@click.option(
    "--on-failure",
    type=click.Choice(["stop", "continue"]),
    default=None,
    help="Override the on_failure behaviour for all suites.",
)
@click.option(
    "--log-file",
    default=None,
    metavar="PATH",
    help="Write request/response bodies for each step to this file (JSON Lines).",
)
def main(suites: Tuple[str, ...], var: Tuple[str, ...], on_failure: str | None, log_file: str | None) -> None:
    """Run one or more API test suites defined in YAML files."""
    cli_vars = {}
    for item in var:
        if "=" not in item:
            reporter.console.print(f"[red]Invalid --var format '{item}', expected KEY=VALUE[/red]")
            sys.exit(2)
        key, _, value = item.partition("=")
        cli_vars[key.strip()] = value.strip()

    any_failed = False

    for suite_path in suites:
        try:
            suite = load_suite(suite_path, cli_vars=cli_vars)
        except LoadError as exc:
            reporter.console.print(f"[bold red]Load error:[/bold red] {exc}")
            any_failed = True
            continue
        except Exception as exc:
            reporter.console.print(f"[bold red]Unexpected error loading {suite_path}:[/bold red] {exc}")
            any_failed = True
            continue

        result = run_suite(suite, global_on_failure=on_failure, log_file=log_file)
        if not result.all_passed:
            any_failed = True

    sys.exit(1 if any_failed else 0)
