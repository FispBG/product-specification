from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    designation: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    format: Mapped[str | None]
    note: Mapped[str | None]


class VersionDocument(Base):
    __tablename__ = "version_documents"

    version_id: Mapped[int] = mapped_column(ForeignKey("versions.id"), primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"), primary_key=True)
    sheet: Mapped[int] = mapped_column(primary_key=True)
