from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, model_validator


class ExpectSpec(BaseModel):
    status: Optional[int] = None
    body: Optional[Dict[str, Any]] = None
    headers: Optional[Dict[str, str]] = None


class Step(BaseModel):
    name: str
    method: str
    url: str
    headers: Optional[Dict[str, str]] = None
    body: Optional[Any] = None
    expect: Optional[ExpectSpec] = None
    capture: Optional[Dict[str, str]] = None
    on_failure: Optional[Literal["stop", "continue"]] = None

    @model_validator(mode="after")
    def normalize_method(self) -> "Step":
        self.method = self.method.upper()
        return self


class TestSuite(BaseModel):
    name: str
    base_url: str
    variables: Dict[str, Any] = Field(default_factory=dict)
    on_failure: Literal["stop", "continue"] = "stop"
    steps: List[Step] = Field(default_factory=list)
