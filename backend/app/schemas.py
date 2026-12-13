"""Request schemas (responses are plain dicts built by the service layer)."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class LoginIn(Strict):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class DemoLoginIn(Strict):
    user_id: str = Field(min_length=1, max_length=40)


class ReadinessIn(Strict):
    answers: dict[str, int]
    notes: str = Field(default="", max_length=2000)


class UseCaseIn(Strict):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=10, max_length=4000)
    team_id: int | None = None
    impact: int = Field(ge=1, le=5)
    effort: int = Field(ge=1, le=5)
    risk_level: Literal["low", "medium", "high"] = "low"
    annual_hours_saved: float = Field(default=0, ge=0, le=1_000_000)
    hourly_cost: float = Field(default=0, ge=0, le=10_000)
    implementation_cost: float = Field(default=0, ge=0, le=100_000_000)
    annual_run_cost: float = Field(default=0, ge=0, le=100_000_000)


class UseCasePatch(Strict):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    description: str | None = Field(default=None, min_length=10, max_length=4000)
    team_id: int | None = None
    impact: int | None = Field(default=None, ge=1, le=5)
    effort: int | None = Field(default=None, ge=1, le=5)
    risk_level: Literal["low", "medium", "high"] | None = None
    annual_hours_saved: float | None = Field(default=None, ge=0, le=1_000_000)
    hourly_cost: float | None = Field(default=None, ge=0, le=10_000)
    implementation_cost: float | None = Field(default=None, ge=0, le=100_000_000)
    annual_run_cost: float | None = Field(default=None, ge=0, le=100_000_000)


class TransitionIn(Strict):
    to: Literal["intake", "evaluating", "pilot", "production", "rejected"]
    reason: str | None = Field(default=None, max_length=1000)


class CheckIn(Strict):
    status: Literal["pending", "met", "not_applicable"]
    note: str | None = Field(default=None, max_length=1000)


class EnrollIn(Strict):
    employee_id: int
    path_id: int


class ModuleIn(Strict):
    module_key: str = Field(min_length=1, max_length=60)


class PathIn(Strict):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(default="", max_length=2000)
    target_roles: list[str] = Field(default_factory=list, max_length=10)
    modules: list[dict] = Field(min_length=1, max_length=30)
    skill_awards: dict[str, int] = Field(default_factory=dict)


class PromptIn(Strict):
    title: str = Field(min_length=3, max_length=160)
    category: str = Field(min_length=2, max_length=40)
    body: str = Field(min_length=5, max_length=8000)
    changelog: str = Field(default="", max_length=300)


class VersionIn(Strict):
    body: str = Field(min_length=5, max_length=8000)
    changelog: str = Field(min_length=3, max_length=300)


class RatingIn(Strict):
    stars: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=500)


class RenderIn(Strict):
    values: dict[str, str] = Field(default_factory=dict)
    version: int | None = None


class SnapshotIn(Strict):
    team_id: int
    week_start: date
    active_users: int = Field(ge=0, le=1_000_000)
    sessions: int = Field(ge=0, le=100_000_000)
    minutes_saved: int = Field(ge=0, le=100_000_000)


class ChatIn(Strict):
    message: str = Field(min_length=1, max_length=20000)
