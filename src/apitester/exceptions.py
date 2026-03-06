class ApiTesterError(Exception):
    """Base exception for all apitester errors."""


class LoadError(ApiTesterError):
    """YAML loading or schema validation failed."""


class InterpolationError(ApiTesterError):
    """Variable interpolation failed (e.g. undefined variable)."""


class CaptureError(ApiTesterError):
    """Failed to extract a value from the response."""


class AssertionError(ApiTesterError):
    """One or more assertions failed."""
