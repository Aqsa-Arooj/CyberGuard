from fastapi import APIRouter, HTTPException

from .. import repository
from ..deps import ClientId, Db, HistoryLimit, OptionalClientId
from ..schemas import UrlAnalysisOut, UrlAnalyzeRequest, UrlCheckOut
from ..services.url_analyzer import UrlAnalysisError, analyze_url

router = APIRouter(prefix="/url", tags=["URL Safety"])


@router.post(
    "/analyze",
    response_model=UrlAnalysisOut,
    summary="Analyze a URL for phishing signs (the site is never visited)",
)
def analyze(body: UrlAnalyzeRequest, conn: Db, client_id: OptionalClientId):
    """Reads the URL text only. If an `X-Client-Token` header is sent, the result is added
    to that client's history (query string and username parts are removed before saving)."""
    try:
        result = analyze_url(body.url)
    except UrlAnalysisError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    saved = False
    if client_id is not None:
        repository.record_url_check(conn, client_id, result["display_url"], result["risk"], result["score"])
        saved = True
    return {
        "risk": result["risk"],
        "score": result["score"],
        "reasons": result["reasons"],
        "checks": result["checks"],
        "display_url": result["display_url"],
        "saved": saved,
    }


@router.get("/history", response_model=list[UrlCheckOut], summary="List your recent URL checks")
def history(conn: Db, client_id: ClientId, limit: HistoryLimit = 20):
    return repository.list_url_checks(conn, client_id, limit)
