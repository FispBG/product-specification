from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, PositiveInt, StringConstraints

from backend.schemas.common import Input, Label, ReadModel
from backend.schemas.specifications import PositionCreate, PositionRead, PositionUpdate


class InsertEdit(Input):
    op: Literal["insert"]
    position: PositionCreate


class UpdateEdit(Input):
    op: Literal["update"]
    num: PositiveInt
    fields: PositionUpdate


class DeleteEdit(Input):
    op: Literal["delete"]
    num: PositiveInt


class ChangeCreate(Input):
    source_version_id: PositiveInt
    code: Label
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    author: Label
    edits: list[Annotated[InsertEdit | UpdateEdit | DeleteEdit, Field(discriminator="op")]] = Field(min_length=1)


class ChangeRead(ReadModel):
    id: int
    code: str
    reason: str
    author: str
    status: Literal["draft", "released"]
    source_version_id: int
    created_at: datetime


class ChangeItemRead(ReadModel):
    old_version_id: int
    new_version_id: int
    role: Literal["main", "dependent"]
    before: list[PositionRead]
    after: list[PositionRead]


class ChangeDetail(ChangeRead):
    items: list[ChangeItemRead]
