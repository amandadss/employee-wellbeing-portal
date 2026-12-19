from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, StrictInt


class Login(BaseModel, extra="forbid"):
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class Profile(BaseModel):
    name: str
    org: str
    role: Literal["employee", "hr"]


class Entry(BaseModel, extra="forbid"):
    id: UUID
    answers: list[StrictInt | None] = Field(min_length=3, max_length=3)
    submit: bool = Field(strict=True)


class Draft(BaseModel):
    id: UUID
    answers: list[int | None]


class Result(Draft):
    score: float
    submitted_at: datetime


class History(BaseModel):
    draft: Draft | None
    latest: Result | None


class Metrics(BaseModel):
    eligible: int
    respondents: int
    participation: float | None


class Summary(Metrics):
    average: float | None = None


class TeamRow(Metrics):
    team: str


class Report(BaseModel):
    teams: list[str]
    summary: Summary
    breakdown: list[TeamRow]
