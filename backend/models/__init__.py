"""Register model tables in the shared SQLAlchemy metadata."""

from backend.models import catalog, changes, documents, specifications

__all__ = ["catalog", "changes", "documents", "specifications"]
