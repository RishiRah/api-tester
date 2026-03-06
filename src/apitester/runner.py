from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import httpx

from .assertions import run_assertions
from .capture import apply_captures
from .exceptions import CaptureError, InterpolationError
from .interpolator import interpolate
from .models import Step, TestSuite
from . import reporter


@dataclass
class StepResult:
    name: str
    passed: bool
    skipped: bool = False
    error: Optional[Exception] = None


@dataclass
class SuiteResult:
    suite_name: str
    step_results: List[StepResult] = field(default_factory=list)

    @property
    def passed(self) -> int:
        return sum(1 for r in self.step_results if r.passed and not r.skipped)

    @property
    def failed(self) -> int:
        return sum(1 for r in self.step_results if not r.passed and not r.skipped and r.error is None)

    @property
    def skipped(self) -> int:
        return sum(1 for r in self.step_results if r.skipped)

    @property
    def errors(self) -> int:
        return sum(1 for r in self.step_results if r.error is not None)

    @property
    def all_passed(self) -> bool:
        return self.failed == 0 and self.errors == 0


def _log_entry(log_file: str, entry: Dict[str, Any]) -> None:
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, default=str, indent=2) + "\n")


def run_suite(suite: TestSuite, global_on_failure: Optional[str] = None, log_file: Optional[str] = None) -> SuiteResult:
    suite_result = SuiteResult(suite_name=suite.name)
    context: Dict[str, Any] = dict(suite.variables)
    context["base_url"] = suite.base_url

    suite_on_failure = global_on_failure or suite.on_failure
    total = len(suite.steps)

    reporter.print_suite_header(suite.name, suite.base_url, total)

    stop = False
    for i, step in enumerate(suite.steps, start=1):
        if stop:
            reporter.print_step_skipped(step.name)
            suite_result.step_results.append(StepResult(name=step.name, passed=False, skipped=True))
            continue

        # Determine effective on_failure for this step
        step_on_failure = step.on_failure or suite_on_failure

        # Build full URL
        try:
            url_path = interpolate(step.url, context)
            full_url = suite.base_url.rstrip("/") + "/" + url_path.lstrip("/")
            headers = interpolate(step.headers or {}, context)
            body = interpolate(step.body, context) if step.body is not None else None
        except InterpolationError as exc:
            reporter.print_step_header(i, total, step.name, step.method, step.url)
            reporter.print_step_error(step.name, exc)
            suite_result.step_results.append(StepResult(name=step.name, passed=False, error=exc))
            if step_on_failure == "stop":
                stop = True
            continue

        reporter.print_step_header(i, total, step.name, step.method, url_path)

        # Make the HTTP request
        try:
            start = time.perf_counter()
            with httpx.Client(follow_redirects=True) as client:
                response = client.request(
                    method=step.method,
                    url=full_url,
                    headers=headers or None,
                    json=body,
                    timeout=30.0,
                )
            elapsed_ms = (time.perf_counter() - start) * 1000
        except httpx.RequestError as exc:
            reporter.print_step_error(step.name, exc)
            suite_result.step_results.append(StepResult(name=step.name, passed=False, error=exc))
            if step_on_failure == "stop":
                stop = True
            continue

        if log_file:
            try:
                resp_body = response.json()
            except Exception:
                resp_body = response.text
            _log_entry(log_file, {
                "suite": suite.name,
                "step": step.name,
                "request": {"method": step.method, "url": full_url, "body": body},
                "response": {"status": response.status_code, "body": resp_body},
            })

        # Run assertions
        assertion_result = run_assertions(step.expect, response)

        if not assertion_result.passed:
            reporter.print_step_fail(step.name, response.status_code, elapsed_ms, assertion_result.failures)
            suite_result.step_results.append(StepResult(name=step.name, passed=False))
            if step_on_failure == "stop":
                stop = True
            continue

        # Apply captures only after all assertions pass
        captured: Dict[str, Any] = {}
        if step.capture:
            try:
                response_body = response.json() if response.content else {}
            except Exception:
                response_body = {}
            try:
                captured = apply_captures(step.capture, response_body, context)
            except CaptureError as exc:
                reporter.print_step_error(step.name, exc)
                suite_result.step_results.append(StepResult(name=step.name, passed=False, error=exc))
                if step_on_failure == "stop":
                    stop = True
                continue

        reporter.print_step_pass(response.status_code, elapsed_ms, captured)
        suite_result.step_results.append(StepResult(name=step.name, passed=True))

    reporter.print_suite_summary(
        suite_result.passed,
        suite_result.failed,
        suite_result.skipped,
        suite_result.errors,
    )
    return suite_result
