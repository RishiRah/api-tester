from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import httpx

from .capture import extract
from .exceptions import CaptureError


@dataclass
class AssertionFailure:
    path: str
    type: str
    expected: str
    actual: str


@dataclass
class AssertionResult:
    failures: List[AssertionFailure] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return len(self.failures) == 0


def _check_directive(path: str, directive: str, actual: Any) -> Optional[AssertionFailure]:
    """Evaluate a single directive against an actual value. Returns failure or None."""
    if directive == "!exists":
        if actual is _MISSING:
            return AssertionFailure(path, "exists", "!exists", "<missing>")
        return None

    if actual is _MISSING:
        return AssertionFailure(path, "value", directive, "<missing>")

    if directive == "!string":
        if not isinstance(actual, str):
            return AssertionFailure(path, "type", "!string", type(actual).__name__)
        return None

    if directive == "!number":
        if not isinstance(actual, (int, float)) or isinstance(actual, bool):
            return AssertionFailure(path, "type", "!number", type(actual).__name__)
        return None

    if directive == "!bool":
        if not isinstance(actual, bool):
            return AssertionFailure(path, "type", "!bool", type(actual).__name__)
        return None

    if directive == "!array":
        if not isinstance(actual, list):
            return AssertionFailure(path, "type", "!array", type(actual).__name__)
        return None

    if directive == "!object":
        if not isinstance(actual, dict):
            return AssertionFailure(path, "type", "!object", type(actual).__name__)
        return None

    if directive.startswith("!contains:"):
        substring = directive[len("!contains:"):]
        if not isinstance(actual, str) or substring not in actual:
            return AssertionFailure(path, "contains", f"!contains:{substring}", repr(actual))
        return None

    if directive.startswith("!regex:"):
        pattern = directive[len("!regex:"):]
        if not isinstance(actual, str) or not re.search(pattern, actual):
            return AssertionFailure(path, "regex", f"!regex:{pattern}", repr(actual))
        return None

    # Exact match
    if actual != directive:
        return AssertionFailure(path, "equals", str(directive), repr(actual))
    return None


_MISSING = object()


def _get_nested(data: Any, dot_path: str) -> Any:
    try:
        return extract(data, dot_path)
    except CaptureError:
        return _MISSING


def evaluate_status(expected: int, actual_status: int) -> Optional[AssertionFailure]:
    if actual_status != expected:
        return AssertionFailure("status", "status", str(expected), str(actual_status))
    return None


def evaluate_body(expected_body: Dict[str, Any], actual_body: Any) -> List[AssertionFailure]:
    failures = []
    for dot_path, directive in expected_body.items():
        actual = _get_nested(actual_body, dot_path)
        failure = _check_directive(f"body.{dot_path}", str(directive), actual)
        if failure:
            failures.append(failure)
    return failures


def evaluate_headers(
    expected_headers: Dict[str, str], actual_headers: httpx.Headers
) -> List[AssertionFailure]:
    failures = []
    for header_name, directive in expected_headers.items():
        actual = actual_headers.get(header_name, _MISSING)
        failure = _check_directive(f"header.{header_name}", directive, actual)
        if failure:
            failures.append(failure)
    return failures


def run_assertions(
    expect,
    response: httpx.Response,
) -> AssertionResult:
    result = AssertionResult()

    if expect is None:
        return result

    if expect.status is not None:
        failure = evaluate_status(expect.status, response.status_code)
        if failure:
            result.failures.append(failure)

    if expect.body is not None:
        try:
            body = response.json()
        except Exception:
            body = response.text
        result.failures.extend(evaluate_body(expect.body, body))

    if expect.headers is not None:
        result.failures.extend(evaluate_headers(expect.headers, response.headers))

    return result
