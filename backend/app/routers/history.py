"""File checks, password checks, quiz results, lesson progress, dashboard, data deletion."""

from fastapi import APIRouter, HTTPException, Response, status

from .. import repository
from ..constants import LESSON_IDS, QUIZ_SETS
from ..deps import ClientId, Db, HistoryLimit
from ..schemas import (
    DashboardOut,
    FileCheckCreate,
    FileCheckOut,
    LessonUpdate,
    PasswordCheckCreate,
    PasswordCheckOut,
    ProgressOut,
    QuizResultCreate,
    QuizResultOut,
    validate_lesson_id,
)

router = APIRouter()


@router.post("/files/checks", status_code=status.HTTP_201_CREATED, tags=["File Integrity"],
             summary="Save a file hash result (hash only, never file contents)")
def add_file_check(body: FileCheckCreate, conn: Db, client_id: ClientId):
    repository.record_file_check(conn, client_id, body.name, body.size, body.sha256, body.result)
    return {"saved": True}


@router.get("/files/checks", response_model=list[FileCheckOut], tags=["File Integrity"],
            summary="List your recent file checks")
def list_file_checks(conn: Db, client_id: ClientId, limit: HistoryLimit = 20):
    return repository.list_file_checks(conn, client_id, limit)


@router.post("/password-checks", status_code=status.HTTP_201_CREATED, tags=["Password"],
             summary="Save a password check score (the password itself is never accepted)")
def add_password_check(body: PasswordCheckCreate, conn: Db, client_id: ClientId):
    repository.record_password_check(conn, client_id, body.score, body.label)
    return {"saved": True}


@router.get("/password-checks", response_model=list[PasswordCheckOut], tags=["Password"],
            summary="List your recent password check scores")
def list_password_checks(conn: Db, client_id: ClientId, limit: HistoryLimit = 20):
    return repository.list_password_checks(conn, client_id, limit)


@router.post("/quiz/results", status_code=status.HTTP_201_CREATED, tags=["Quiz"],
             summary="Save a finished quiz score")
def add_quiz_result(body: QuizResultCreate, conn: Db, client_id: ClientId):
    title = QUIZ_SETS[body.set_id]["title"]  # title comes from the server, not the client
    repository.record_quiz_result(conn, client_id, body.set_id, title, body.score, body.total)
    return {"saved": True}


@router.get("/quiz/results", response_model=list[QuizResultOut], tags=["Quiz"],
            summary="List your recent quiz results")
def list_quiz_results(conn: Db, client_id: ClientId, limit: HistoryLimit = 20):
    return repository.list_quiz_results(conn, client_id, limit)


@router.get("/progress", response_model=ProgressOut, tags=["Learning"], summary="Completed lessons")
def get_progress(conn: Db, client_id: ClientId):
    return {"completed": repository.list_completed_lessons(conn, client_id), "total": len(LESSON_IDS)}


@router.put("/progress/lessons/{lesson_id}", response_model=ProgressOut, tags=["Learning"],
            summary="Mark a lesson complete or not complete")
def update_lesson(lesson_id: str, body: LessonUpdate, conn: Db, client_id: ClientId):
    try:
        validate_lesson_id(lesson_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Lesson not found.") from exc
    repository.set_lesson(conn, client_id, lesson_id, body.completed)
    return {"completed": repository.list_completed_lessons(conn, client_id), "total": len(LESSON_IDS)}


@router.get("/dashboard", response_model=DashboardOut, tags=["Dashboard"],
            summary="Summary calculated from your real saved activity")
def dashboard(conn: Db, client_id: ClientId):
    return repository.dashboard_summary(conn, client_id)


@router.delete("/data", status_code=status.HTTP_204_NO_CONTENT, tags=["Privacy"],
               summary="Delete all data stored for this client token")
def delete_data(conn: Db, client_id: ClientId):
    repository.delete_client_data(conn, client_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
