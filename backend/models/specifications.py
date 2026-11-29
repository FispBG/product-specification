from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, utc_now


class Version(Base):
    __tablename__ = "versions"
    __table_args__ = (UniqueConstraint("product_id", "revision"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    revision: Mapped[int]
    status: Mapped[str] = mapped_column(default="draft")
    previous_version_id: Mapped[int | None] = mapped_column(ForeignKey("versions.id"))
    base_version_id: Mapped[int | None] = mapped_column(ForeignKey("versions.id"))
    note: Mapped[str] = mapped_column(default="")
    created_at: Mapped[datetime] = mapped_column(default=utc_now)


class Position(Base):
    __tablename__ = "positions"
    __table_args__ = (CheckConstraint("num > 0 AND quantity > 0 AND for_quantity > 0 AND sheet > 0"),)

    version_id: Mapped[int] = mapped_column(ForeignKey("versions.id"), primary_key=True)
    num: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    use_version_id: Mapped[int | None] = mapped_column(ForeignKey("versions.id"))
    quantity: Mapped[int]
    for_quantity: Mapped[int] = mapped_column(default=1)
    is_base: Mapped[bool] = mapped_column(default=False)
    draw_pos: Mapped[int | None]
    sheet: Mapped[int] = mapped_column(default=1)
    format: Mapped[str | None]
    zone: Mapped[str | None]
    note: Mapped[str | None]
