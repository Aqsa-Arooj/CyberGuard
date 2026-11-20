from fastapi import APIRouter

from ..schemas import HealthOut

router = APIRouter(tags=["Health"])

API_VERSION = "0.2.0"


@router.get("/health", response_model=HealthOut, summary="Check that the API is running")
def health():
    return {"status": "ok", "version": API_VERSION}
