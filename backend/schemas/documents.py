from pydantic import BaseModel, PositiveInt, model_validator

from backend.schemas.common import Input, Label, Note, ReadModel


class DocumentCreate(Input):
    designation: Label
    name: Label
    format: Label | None = None
    note: Note | None = None


class DocumentRead(DocumentCreate, ReadModel):
    id: int


class DocumentLinkCreate(Input):
    document_id: PositiveInt | None = None
    document: DocumentCreate | None = None
    sheet: PositiveInt = 1

    @model_validator(mode="after")
    def exactly_one_document(self):
        if (self.document_id is None) == (self.document is None):
            raise ValueError("Выберите существующий документ или заполните новый.")
        return self


class DocumentLinkRead(BaseModel):
    version_id: int
    sheet: int
    document: DocumentRead
