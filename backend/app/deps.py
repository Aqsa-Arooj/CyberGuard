"""Shared FastAPI dependencies: settings, database connection, anonymous client identity."""

import sqlite3
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Query, Request

from . import repository
from .config import Settings
from .database import connect
from .tokens import hash_token, is_valid_token


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(settings: Annotated[Settings, Depends(get_settings)]):
    conn = connect(settings.database_path)
    try:
        yield conn
    finally:
        conn.close()


Db = Annotated[sqlite3.Connection, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]
TokenHeader = Annotated[str | None, Header(description="Anonymous client token (32-128 URL-safe characters).")]


def _resolve(conn: sqlite3.Connection, settings: Settings, token: str) -> int:
    if not is_valid_token(token):
        raise HTTPException(status_code=401, detail="Invalid client token.")
    try:
        return repository.get_or_create_client(conn, hash_token(token), settings.max_clients)
    except repository.CapacityError as exc:
        raise HTTPException(status_code=503, detail="The service is full. Please try again later.") from exc


def require_client(conn: Db, settings: AppSettings, x_client_token: TokenHeader = None) -> int:
    if x_client_token is None:
        raise HTTPException(status_code=401, detail="Missing X-Client-Token header.")
    return _resolve(conn, settings, x_client_token)


def optional_client(conn: Db, settings: AppSettings, x_client_token: TokenHeader = None) -> int | None:
    if x_client_token is None:
        return None
    return _resolve(conn, settings, x_client_token)


ClientId = Annotated[int, Depends(require_client)]
OptionalClientId = Annotated[int | None, Depends(optional_client)]
HistoryLimit = Annotated[int, Query(ge=1, le=100, description="Maximum number of items to return.")]
