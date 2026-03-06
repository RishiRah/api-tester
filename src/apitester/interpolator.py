from typing import Any, Dict

from jinja2 import Environment, StrictUndefined, TemplateSyntaxError, UndefinedError

from .exceptions import InterpolationError

_env = Environment(
    variable_start_string="{{",
    variable_end_string="}}",
    undefined=StrictUndefined,
    autoescape=False,
)


def _render(template_str: str, context: Dict[str, Any]) -> str:
    try:
        tmpl = _env.from_string(template_str)
        return tmpl.render(**context)
    except UndefinedError as exc:
        raise InterpolationError(f"Undefined variable: {exc}") from exc
    except TemplateSyntaxError as exc:
        raise InterpolationError(f"Template syntax error: {exc}") from exc


def interpolate(value: Any, context: Dict[str, Any]) -> Any:
    """Recursively interpolate {{variable}} placeholders in strings, dicts, and lists."""
    if isinstance(value, str):
        return _render(value, context)
    if isinstance(value, dict):
        return {k: interpolate(v, context) for k, v in value.items()}
    if isinstance(value, list):
        return [interpolate(item, context) for item in value]
    return value
