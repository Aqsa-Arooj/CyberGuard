import pytest
from pydantic import ValidationError

from app.constants import FILE_RESULTS, LESSON_IDS, PASSWORD_LABELS, QUIZ_SETS
from app.schemas import (
    FileCheckCreate,
    LessonUpdate,
    PasswordCheckCreate,
    QuizResultCreate,
    UrlAnalyzeRequest,
    validate_lesson_id,
)

H = "AbCdEf0123456789" * 4  # 64 hex characters


def test_url_request_limits_and_extra_fields():
    assert UrlAnalyzeRequest(url="  https://a.example  ").url == "https://a.example"
    for bad in ({"url": ""}, {"url": "   "}, {"url": "x" * 2049}, {}, {"url": "a", "extra": 1}, {"url": 5}):
        with pytest.raises(ValidationError):
            UrlAnalyzeRequest(**bad)


def test_file_check_valid_is_normalized():
    m = FileCheckCreate(name="C:\\Users\\me\\docs/report.pdf", size=10, sha256=H, result="Hashed")
    assert m.name == "report.pdf" and m.sha256 == H.lower()


@pytest.mark.parametrize("bad", [
    {"sha256": "abc"}, {"sha256": "g" * 64}, {"sha256": H + "0"}, {"size": -1}, {"size": 2**41},
    {"result": "Passed"}, {"name": ""}, {"name": "dir/"}, {"name": "\x00\x01"}, {"name": "n" * 256},
    {"content": "file bytes"},  # extra field: file contents are refused
])
def test_file_check_invalid(bad):
    data = {"name": "a.txt", "size": 1, "sha256": H, "result": "Hashed", **bad}
    with pytest.raises(ValidationError):
        FileCheckCreate(**data)


def test_file_name_control_characters_are_removed():
    assert FileCheckCreate(name="a\x00b\n.txt", size=1, sha256=H, result="Match").name == "ab.txt"


def test_password_check_accepts_only_score_and_label():
    assert PasswordCheckCreate(score=55, label="Fair").score == 55
    for bad in ({"score": 101, "label": "Fair"}, {"score": -1, "label": "Fair"}, {"score": 5, "label": "Meh"},
                {"score": 5, "label": "Weak", "password": "hunter2"}, {"score": 5.5, "label": "Weak"}):
        with pytest.raises(ValidationError):
            PasswordCheckCreate(**bad)


def test_password_field_is_never_part_of_any_model():
    for model in (PasswordCheckCreate, FileCheckCreate, QuizResultCreate, UrlAnalyzeRequest, LessonUpdate):
        assert "password" not in model.model_fields


def test_quiz_result_rules():
    assert QuizResultCreate(set_id="general", score=7, total=7).score == 7
    for bad in (
        {"set_id": "nope", "score": 1, "total": 7},
        {"set_id": "general", "score": 1, "total": 6},   # wrong total for this quiz
        {"set_id": "general", "score": 8, "total": 7},   # score above total
        {"set_id": "general", "score": -1, "total": 7},
        {"set_id": "general", "score": 1, "total": 7, "set_title": "Hacked"},
    ):
        with pytest.raises(ValidationError):
            QuizResultCreate(**bad)


def test_lesson_validation():
    assert LessonUpdate(completed=True).completed is True
    with pytest.raises(ValidationError):
        LessonUpdate(completed=True, extra=1)
    assert validate_lesson_id("malware") == "malware"
    for bad in ("", "nope", "../etc/passwd", "malware "):
        with pytest.raises(ValueError):
            validate_lesson_id(bad)


def test_backend_constants_match_the_frontend_content():
    """Keeps backend lesson and quiz data in sync with src/data (the frontend)."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[2] / "src" / "data"
    if not root.exists():
        pytest.skip("frontend sources not found")
    lessons = re.findall(r'id: "([a-z-]+)"', (root / "lessons.js").read_text())
    assert tuple(lessons) == LESSON_IDS
    quizzes = (root / "quizzes.js").read_text()
    for set_id, info in QUIZ_SETS.items():
        block = quizzes.split(f'id: "{set_id}"')[1].split("\n  },")[0]
        assert block.count("options: [") == info["total"], set_id
        assert info["title"] in quizzes


def test_literal_types_match_constants():
    assert set(FILE_RESULTS) == {"Hashed", "Match", "Mismatch"}
    assert PASSWORD_LABELS == ("Very weak", "Weak", "Fair", "Strong", "Very strong")
