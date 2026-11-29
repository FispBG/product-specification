from fastapi import APIRouter, Response
from pydantic import PositiveInt
from sqlalchemy import select

from backend.services import specifications
from backend.services.errors import DomainError
from backend.database.session import atomic
from backend.models.catalog import Product, ProductClass
from backend.models.documents import Document, VersionDocument
from backend.models.specifications import Position, Version
from backend.routers.dependencies import DbSession
from backend.schemas.documents import DocumentLinkCreate, DocumentLinkRead, DocumentRead
from backend.schemas.specifications import ExpandedRow, PositionCreate, PositionRead, PositionUpdate, ReportRead, SummaryRow, VersionRead


router = APIRouter(tags=["Спецификации"])


@router.get("/versions/{version_id}/positions", response_model=list[PositionRead])
def list_positions(version_id: PositiveInt, session: DbSession):
    specifications.require(session, Version, version_id, "Редакция")
    return specifications.positions(session, version_id)


@router.post("/versions/{version_id}/positions", response_model=PositionRead, status_code=201)
def create_position(version_id: PositiveInt, data: PositionCreate, session: DbSession):
    with atomic(session):
        version = specifications.require(session, Version, version_id, "Редакция")
        specifications.require_editable(session, version)
        row = specifications.add_position(session, version, data.model_dump())
        specifications.check_cycles(session, version)
    return row


@router.patch("/versions/{version_id}/positions/{num}", response_model=PositionRead)
def patch_position(version_id: PositiveInt, num: PositiveInt, data: PositionUpdate, session: DbSession):
    with atomic(session):
        version = specifications.require(session, Version, version_id, "Редакция")
        specifications.require_editable(session, version)
        row = specifications.update_position(session, version, num, data.model_dump(exclude_unset=True))
        specifications.check_cycles(session, version)
    return row


@router.delete("/versions/{version_id}/positions/{num}", status_code=204)
def delete_position(version_id: PositiveInt, num: PositiveInt, session: DbSession):
    with atomic(session):
        version = specifications.require(session, Version, version_id, "Редакция")
        specifications.require_editable(session, version)
        session.delete(specifications.require(session, Position, (version_id, num), "Строка спецификации"))


@router.get("/versions/{version_id}/expanded", response_model=list[ExpandedRow])
def expand_version(version_id: PositiveInt, session: DbSession, amount: PositiveInt = 1):
    version = specifications.require(session, Version, version_id, "Редакция")
    return specifications.expanded_rows(session, version, amount)


@router.get("/versions/{version_id}/summary", response_model=list[SummaryRow])
def version_summary(version_id: PositiveInt, session: DbSession, amount: PositiveInt = 1,
                    class_id: PositiveInt | None = None):
    version = specifications.require(session, Version, version_id, "Редакция")
    return specifications.summary_rows(session, specifications.expanded_rows(session, version, amount), class_id)


@router.post("/versions/{version_id}/release", response_model=VersionRead)
def release_version(version_id: PositiveInt, session: DbSession):
    with atomic(session):
        version = specifications.require(session, Version, version_id, "Редакция")
        specifications.require_editable(session, version)
        current = specifications.current_version(session, version.product_id)
        if current and current.revision > version.revision:
            raise DomainError("У изделия уже выпущена более новая редакция.", 409)
        specifications.validate_version(session, version)
        version.status = "released"
    return specifications.version_read(version, current_id=version.id)


@router.get("/documents", response_model=list[DocumentRead], tags=["Документы"])
def list_documents(session: DbSession):
    return session.scalars(select(Document).order_by(Document.designation)).all()


@router.get("/versions/{version_id}/documents", response_model=list[DocumentLinkRead], tags=["Документы"])
def list_version_documents(version_id: PositiveInt, session: DbSession):
    specifications.require(session, Version, version_id, "Редакция")
    rows = session.execute(select(VersionDocument, Document).join(Document).where(
        VersionDocument.version_id == version_id,
    ).order_by(VersionDocument.sheet, Document.designation))
    return [DocumentLinkRead(version_id=version_id, sheet=link.sheet, document=document) for link, document in rows]


@router.post("/versions/{version_id}/documents", response_model=DocumentLinkRead, status_code=201, tags=["Документы"])
def link_document(version_id: PositiveInt, data: DocumentLinkCreate, session: DbSession):
    with atomic(session):
        version = specifications.require(session, Version, version_id, "Редакция")
        specifications.require_editable(session, version)
        if data.document is not None:
            document = Document(**data.document.model_dump())
            session.add(document)
            session.flush()
        else:
            document = specifications.require(session, Document, data.document_id, "Документ")
        session.add(VersionDocument(version_id=version_id, document_id=document.id, sheet=data.sheet))
    return DocumentLinkRead(version_id=version_id, sheet=data.sheet, document=document)


@router.get("/versions/{version_id}/report", response_model=ReportRead)
def version_report(version_id: PositiveInt, session: DbSession, amount: PositiveInt = 1,
                   class_id: PositiveInt | None = None):
    version = specifications.require(session, Version, version_id, "Редакция")
    expanded = specifications.expanded_rows(session, version, amount)
    assemblies = set(session.scalars(select(Product.id).join(ProductClass).where(ProductClass.is_assembly.is_(True))))
    result = ReportRead(
        version=version, amount=amount, composition=specifications.positions(session, version_id), expanded=expanded,
        summary=specifications.summary_rows(session, expanded, class_id), unresolved_assemblies=[
            row for row in expanded if row.use_version_id is None and row.product_id in assemblies
        ],
    )
    return Response(result.model_dump_json(), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="version-{version_id}-report.json"'})
