from datetime import datetime

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, utc_now


class ChangeSet(Base):
    __tablename__ = "change_sets"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(unique=True)
    reason: Mapped[str]
    author: Mapped[str]
    status: Mapped[str] = mapped_column(default="draft")
    source_version_id: Mapped[int] = mapped_column(ForeignKey("versions.id"))
    created_at: Mapped[datetime] = mapped_column(default=utc_now)


class ChangeItem(Base):
    __tablename__ = "change_items"

    change_id: Mapped[int] = mapped_column(ForeignKey("change_sets.id"), primary_key=True)
    old_version_id: Mapped[int] = mapped_column(ForeignKey("versions.id"), primary_key=True)
    new_version_id: Mapped[int] = mapped_column(ForeignKey("versions.id"), unique=True)
    role: Mapped[str]
    before: Mapped[list[dict]] = mapped_column(JSON)
    after: Mapped[list[dict]] = mapped_column(JSON)
