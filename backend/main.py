"""Vercel Services ASGI entry point; local development uses app.main:app."""

from app.main import app

__all__ = ["app"]
