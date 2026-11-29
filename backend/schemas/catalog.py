from pydantic import PositiveInt

from backend.schemas.common import Input, Label, ReadModel


class ClassRead(ReadModel):
    id: int
    name: str
    parent_id: int | None
    is_assembly: bool


class UnitRead(ReadModel):
    id: int
    name: str
    symbol: str


class ProductCreate(Input):
    designation: Label | None = None
    name: Label
    class_id: PositiveInt
    unit_id: PositiveInt


class ProductRead(ReadModel):
    id: int
    designation: str | None
    name: str
    class_id: int
    unit_id: int
    base_product_id: int | None
