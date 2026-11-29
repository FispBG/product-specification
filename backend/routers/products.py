from fastapi import APIRouter
from pydantic import PositiveInt
from sqlalchemy import select

from backend.services.specifications import copy_version, require, version_read
from backend.services.errors import DomainError
from backend.database.session import atomic
from backend.models.catalog import Product, ProductClass, Unit
from backend.models.changes import ChangeItem
from backend.models.specifications import Version
from backend.routers.dependencies import DbSession
from backend.schemas.catalog import ClassRead, ProductCreate, ProductRead, UnitRead
from backend.schemas.specifications import ModificationCreate, ModificationRead, VersionCreate, VersionRead


router = APIRouter(tags=["Изделия"])


@router.get("/products", response_model=list[ProductRead])
def list_products(session: DbSession):
    return session.scalars(select(Product).order_by(Product.id)).all()


@router.post("/products", response_model=ProductRead, status_code=201)
def create_product(data: ProductCreate, session: DbSession):
    with atomic(session):
        require(session, ProductClass, data.class_id, "Класс изделия")
        require(session, Unit, data.unit_id, "Единица измерения")
        product = Product(**data.model_dump())
        session.add(product)
    return product


@router.get("/classes", response_model=list[ClassRead])
def list_classes(session: DbSession):
    return session.scalars(select(ProductClass).order_by(ProductClass.id)).all()


@router.get("/units", response_model=list[UnitRead])
def list_units(session: DbSession):
    return session.scalars(select(Unit).order_by(Unit.id)).all()


@router.get("/products/{product_id}/versions", response_model=list[VersionRead])
def list_versions(product_id: PositiveInt, session: DbSession):
    require(session, Product, product_id, "Изделие")
    rows = session.execute(select(Version, ChangeItem.change_id).outerjoin(
        ChangeItem, ChangeItem.new_version_id == Version.id,
    ).where(Version.product_id == product_id).order_by(Version.revision.desc())).all()
    current_id = next((version.id for version, _ in rows if version.status == "released"), None)
    return [version_read(version, current_id, change_id) for version, change_id in rows]


@router.post("/products/{product_id}/versions", response_model=VersionRead, status_code=201)
def create_version(product_id: PositiveInt, data: VersionCreate, session: DbSession):
    with atomic(session):
        product = require(session, Product, product_id, "Изделие")
        source = None
        if data.source_version_id is not None:
            source = require(session, Version, data.source_version_id, "Исходная редакция")
            if source.product_id != product_id or source.status != "released":
                raise DomainError("Выберите выпущенную редакцию этого изделия.", 409)
        if product.base_product_id is not None and source is None:
            raise DomainError("Для новой редакции модификации выберите выпущенную редакцию.", 409)
        version = copy_version(session, product_id, source, base_version_id=source.base_version_id if source else None,
                               note=data.note)
    return version


@router.post("/products/{product_id}/modifications", response_model=ModificationRead, status_code=201)
def create_modification(product_id: PositiveInt, data: ModificationCreate, session: DbSession):
    with atomic(session):
        base = require(session, Product, product_id, "Базовое изделие")
        source = require(session, Version, data.base_version_id, "Базовая редакция")
        if base.base_product_id is not None or source.product_id != product_id or source.status != "released":
            raise DomainError("Выберите выпущенную редакцию основного изделия.", 409)
        product = Product(designation=data.designation, name=data.name, class_id=base.class_id,
                          unit_id=base.unit_id, base_product_id=base.id)
        session.add(product)
        session.flush()
        version = copy_version(session, product.id, source, base_version_id=source.id, inherited=True)
    return ModificationRead(product=product, version=version)
