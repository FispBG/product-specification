from datetime import datetime
from typing import Literal

from pydantic import BaseModel, PositiveInt, model_validator

from backend.schemas.catalog import ProductRead
from backend.schemas.common import Input, Label, Note, ReadModel


class VersionCreate(Input):
    source_version_id: PositiveInt | None = None
    note: Note = ""


class VersionRead(ReadModel):
    id: int
    product_id: int
    revision: int
    status: Literal["draft", "released"]
    previous_version_id: int | None
    base_version_id: int | None
    note: str
    created_at: datetime
    change_id: int | None = None
    current: bool = False


class ModificationCreate(Input):
    base_version_id: PositiveInt
    designation: Label
    name: Label


class ModificationRead(BaseModel):
    product: ProductRead
    version: VersionRead


class PositionCreate(Input):
    product_id: PositiveInt
    use_version_id: PositiveInt | None = None
    quantity: PositiveInt
    for_quantity: PositiveInt = 1
    draw_pos: PositiveInt | None = None
    sheet: PositiveInt = 1
    format: Label | None = None
    zone: Label | None = None
    note: Note | None = None


class PositionUpdate(Input):
    product_id: PositiveInt | None = None
    use_version_id: PositiveInt | None = None
    quantity: PositiveInt | None = None
    for_quantity: PositiveInt | None = None
    draw_pos: PositiveInt | None = None
    sheet: PositiveInt | None = None
    format: Label | None = None
    zone: Label | None = None
    note: Note | None = None

    @model_validator(mode="after")
    def require_updates(self):
        if not self.model_fields_set:
            raise ValueError("Укажите хотя бы одно поле строки.")
        for field in self.model_fields_set & {"product_id", "quantity", "for_quantity", "sheet"}:
            if getattr(self, field) is None:
                raise ValueError(f"Поле {field} обязательно.")
        return self


class PositionRead(PositionCreate, ReadModel):
    num: int
    is_base: bool


class ExpandedRow(BaseModel):
    path: list[int]
    product_id: int
    use_version_id: int | None
    quantity: str
    name: str
    unit: str


class SummaryRow(BaseModel):
    product_id: int
    name: str
    quantity: str
    unit: str


class ReportRead(BaseModel):
    version: VersionRead
    amount: int
    composition: list[PositionRead]
    expanded: list[ExpandedRow]
    summary: list[SummaryRow]
    unresolved_assemblies: list[ExpandedRow]
