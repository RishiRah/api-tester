from typing import Any, Dict

from .exceptions import CaptureError


def extract(data: Any, path: str) -> Any:
    """Extract a value from a nested dict/list using dot-notation path."""
    parts = path.split(".")
    current = data
    for part in parts:
        if isinstance(current, dict):
            if part not in current:
                raise CaptureError(f"Key '{part}' not found at path '{path}'")
            current = current[part]
        elif isinstance(current, list):
            try:
                index = int(part)
            except ValueError:
                raise CaptureError(
                    f"Cannot index list with non-integer '{part}' at path '{path}'"
                )
            try:
                current = current[index]
            except IndexError:
                raise CaptureError(
                    f"List index {index} out of range at path '{path}'"
                )
        else:
            raise CaptureError(
                f"Cannot traverse into {type(current).__name__} at '{part}' in path '{path}'"
            )
    return current


def apply_captures(
    captures: Dict[str, str], response_body: Any, context: Dict[str, Any]
) -> Dict[str, str]:
    """Extract captured values from response_body and return {var_name: value} dict."""
    captured = {}
    for var_name, path in captures.items():
        value = extract(response_body, path)
        captured[var_name] = value
        context[var_name] = value
    return captured
