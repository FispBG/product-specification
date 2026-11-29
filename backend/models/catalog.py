from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base


class Unit(Base):
    __tablename__ = "units"

    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]


class ProductClass(Base):
    __tablename__ = "product_classes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("product_classes.id"))
    is_assembly: Mapped[bool] = mapped_column(default=False)


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    designation: Mapped[str | None] = mapped_column(unique=True)
    name: Mapped[str]
    class_id: Mapped[int] = mapped_column(ForeignKey("product_classes.id"), index=True)
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"))
    base_product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"))
    last_position_num: Mapped[int] = mapped_column(default=0)
