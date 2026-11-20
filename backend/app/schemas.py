"""Request and response models. Unknown fields are rejected and sizes are limited."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .constants import FILE_RESULTS, LESSON_IDS, PASSWORD_LABELS, QUIZ_SETS
from .services.url_analyzer import MAX_URL_LENGTH


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ---- requests ------------------------------------------------------------------------

class UrlAnalyzeRequest(StrictModel):
    url: str = Field(min_length=1, max_length=MAX_URL_LENGTH)


class FileCheckCreate(StrictModel):
    """The file is hashed in the browser. Only its name, size and hash are sent. Never the content."""

    name: str = Field(min_length=1, max_length=255)
    size: int = Field(ge=0, le=2**40)
    sha256: str = Field(pattern=r"^[A-Fa-f0-9]{64}$")
    result: Literal["Hashed", "Match", "Mismatch"]

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = re.sub(r"[\x00-\x1f\x7f]", "", value)
        value = re.split(r"[\\/]", value)[-1].strip()  # keep the file name, drop any folder path
        if not value:
            raise ValueError("File name is empty.")
        return value

    @field_validator("sha256")
    @classmethod
    def lower_hash(cls, value: str) -> str:
        return value.lower()


class PasswordCheckCreate(StrictModel):
    """Only the score and label are accepted. There is intentionally no field for a password."""

    score: int = Field(ge=0, le=100)
    label: Literal["Very weak", "Weak", "Fair", "Strong", "Very strong"]


class QuizResultCreate(StrictModel):
    set_id: str = Field(max_length=40)
    score: int = Field(ge=0, le=1000)
    total: int = Field(ge=1, le=1000)

    @model_validator(mode="after")
    def check_against_known_sets(self):
        known = QUIZ_SETS.get(self.set_id)
        if known is None:
            raise ValueError("Unknown quiz set.")
        if self.total != known["total"]:
            raise ValueError("Total does not match this quiz.")
        if self.score > self.total:
            raise ValueError("Score cannot be higher than the total.")
        return self


class LessonUpdate(StrictModel):
    completed: bool


def validate_lesson_id(lesson_id: str) -> str:
    if lesson_id not in LESSON_IDS:
        raise ValueError("Unknown lesson.")
    return lesson_id


# ---- responses -----------------------------------------------------------------------

class CheckOut(BaseModel):
    name: str
    passed: bool
    detail: str


class UrlAnalysisOut(BaseModel):
    risk: Literal["Low", "Medium", "High"]
    score: int
    reasons: list[str]
    checks: list[CheckOut]
    display_url: str = Field(description="The URL without username, query string and fragment.")
    saved: bool = Field(description="True when the result was added to this client's history.")


class UrlCheckOut(BaseModel):
    url: str
    risk: Literal["Low", "Medium", "High"]
    score: int
    created_at: str


class FileCheckOut(BaseModel):
    name: str
    size: int
    sha256: str
    result: Literal["Hashed", "Match", "Mismatch"]
    created_at: str


class PasswordCheckOut(BaseModel):
    score: int
    label: str
    created_at: str


class QuizResultOut(BaseModel):
    set_id: str
    set_title: str
    score: int
    total: int
    created_at: str


class ProgressOut(BaseModel):
    completed: list[str]
    total: int


class ActivityOut(BaseModel):
    text: str
    created_at: str


class DashboardOut(BaseModel):
    completed_checks: int
    url_checks: int
    file_checks: int
    password_checks: int
    quizzes_taken: int
    average_quiz_percent: int | None
    lessons_completed: int
    lessons_total: int
    recent_activity: list[ActivityOut]


class HealthOut(BaseModel):
    status: Literal["ok"]
    version: str


# Re-exported so tests can confirm the constants stay in sync with the models.
__all__ = ["FILE_RESULTS", "PASSWORD_LABELS"]
