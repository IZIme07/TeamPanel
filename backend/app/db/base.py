"""
SQLAlchemy Base Configuration.

This module defines the Base class used by all models.
"""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


__all__ = ["Base"]
