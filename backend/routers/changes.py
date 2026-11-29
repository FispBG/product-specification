from fastapi import APIRouter
from pydantic import PositiveInt
from sqlalchemy import select

from backend.services import changes
from backend.services.specifications import require
from backend.database.session import atomic
from backend.models.changes import ChangeSet
from backend.routers.dependencies import DbSession
from backend.schemas.changes import ChangeCreate, ChangeDetail, ChangeRead


router = APIRouter(prefix="/changes", tags=["Изменения"])


@router.get("", response_model=list[ChangeRead])
def list_changes(session: DbSession):
    return session.scalars(select(ChangeSet).order_by(ChangeSet.id.desc())).all()


@router.get("/{change_id}", response_model=ChangeDetail)
def change_detail(change_id: PositiveInt, session: DbSession):
    return changes.journal(session, require(session, ChangeSet, change_id, "Группа изменений"))


@router.post("", response_model=ChangeDetail, status_code=201)
def create_change(data: ChangeCreate, session: DbSession):
    with atomic(session):
        return changes.create_change(session, data)


@router.post("/{change_id}/release", response_model=ChangeDetail)
def release_change(change_id: PositiveInt, session: DbSession):
    with atomic(session):
        return changes.release_change(session, require(session, ChangeSet, change_id, "Группа изменений"))
