"""Entry point for the server:  uvicorn app.asgi:app --reload"""

from .main import create_app

app = create_app()
