from collections import defaultdict
from fractions import Fraction

from sqlalchemy import func, select

from backend.services.errors import DomainError
from backend.models.catalog import Product, ProductClass, Unit
from backend.models.changes import ChangeItem
from backend.models.documents import VersionDocument
from backend.models.specifications import Position, Version
from backend.schemas.specifications import ExpandedRow, PositionRead, SummaryRow, VersionRead


def require(session, model, identity, label):
    row = session.get(model, identity)
    if row is None:
        raise DomainError(f"{label} не найден(а).", 404)
    return row


def current_version(session, product_id):
    return session.scalar(select(Version).where(
        Version.product_id == product_id, Version.status == "released",
    ).order_by(Version.revision.desc()).limit(1))


def version_read(version, current_id=None, change_id=None):
    result = VersionRead.model_validate(version)
    result.current = version.id == current_id
    result.change_id = change_id
    return result


def positions(session, version_id):
    return session.scalars(select(Position).where(Position.version_id == version_id).order_by(Position.num)).all()


def snapshot(session, version_id):
    return [PositionRead.model_validate(row).model_dump() for row in positions(session, version_id)]


def copy_version(session, product_id, source=None, *, base_version_id=None, inherited=False, note=""):
    latest = session.scalar(select(func.max(Version.revision)).where(Version.product_id == product_id))
    version = Version(
        product_id=product_id, revision=(latest or 0) + 1, note=note,
        previous_version_id=source.id if source and source.product_id == product_id else None,
        base_version_id=base_version_id,
    )
    session.add(version)
    session.flush()
    if source:
        for fields in snapshot(session, source.id):
            if inherited:
                fields["is_base"] = True
            session.add(Position(version_id=version.id, **fields))
        for link in session.scalars(select(VersionDocument).where(VersionDocument.version_id == source.id)):
            session.add(VersionDocument(version_id=version.id, document_id=link.document_id, sheet=link.sheet))
    session.flush()
    return version


def require_editable(session, version):
    if version.status != "draft":
        raise DomainError("Выпущенная редакция доступна только для просмотра.", 409)
    grouped = session.scalar(select(ChangeItem.change_id).where(ChangeItem.new_version_id == version.id))
    if grouped is not None:
        raise DomainError("Редакция входит в группу изменений. Выпустите группу через журнал.", 409)


def component_version(session, product_id, version_id):
    product = require(session, Product, product_id, "Компонент")
    category = require(session, ProductClass, product.class_id, "Класс изделия")
    if not category.is_assembly:
        if version_id is not None:
            raise DomainError("Редакцию можно указать только для сборочной единицы.")
        return None
    child = (require(session, Version, version_id, "Редакция узла") if version_id is not None
             else current_version(session, product_id))
    if child is None or child.product_id != product_id or child.status != "released":
        raise DomainError("Для сборочной единицы нужна её выпущенная редакция.", 409)
    return child.id


def add_position(session, version, fields):
    product = require(session, Product, version.product_id, "Изделие")
    largest = session.scalar(select(func.max(Position.num)).join(Version, Version.id == Position.version_id)
                             .where(Version.product_id == product.id))
    product.last_position_num = max(largest or 0, product.last_position_num) + 1
    fields["use_version_id"] = component_version(session, fields["product_id"], fields.get("use_version_id"))
    row = Position(version_id=version.id, num=product.last_position_num, **fields)
    session.add(row)
    session.flush()
    return row


def update_position(session, version, num, fields):
    row = require(session, Position, (version.id, num), "Строка спецификации")
    if "use_version_id" in fields or fields.get("product_id", row.product_id) != row.product_id:
        fields["use_version_id"] = component_version(
            session, fields.get("product_id", row.product_id), fields.get("use_version_id"),
        )
    for field, value in fields.items():
        setattr(row, field, value)
    row.is_base = False
    session.flush()
    return row


def walk(session, version, amount=1):
    cached = {}

    def rows_for(version_id):
        if version_id not in cached:
            cached[version_id] = positions(session, version_id)
        return iter(cached[version_id])

    stack = [(rows_for(version.id), Fraction(amount), (), frozenset({version.product_id}))]
    while stack:
        rows, multiplier, path, ancestors = stack[-1]
        row = next(rows, None)
        if row is None:
            stack.pop()
            continue
        if row.product_id in ancestors:
            raise DomainError("Обнаружен цикл в составе изделия.", 409)
        quantity = multiplier * Fraction(row.quantity, row.for_quantity)
        current_path = (*path, row.num)
        yield row, current_path, quantity
        if row.use_version_id is not None:
            stack.append((rows_for(row.use_version_id), quantity, current_path, ancestors | {row.product_id}))


def check_cycles(session, version):
    for _ in walk(session, version):
        pass


def validate_version(session, version, group=()):
    rows = positions(session, version.id)
    if not rows:
        raise DomainError("Добавьте хотя бы одну строку спецификации.", 409)
    product = require(session, Product, version.product_id, "Изделие")
    if version.base_version_id is not None:
        base = require(session, Version, version.base_version_id, "Базовая редакция")
        if base.product_id != product.base_product_id or (base.status != "released" and base.id not in group):
            raise DomainError("Неверная базовая редакция модификации.", 409)
    elif product.base_product_id is not None:
        raise DomainError("У модификации отсутствует базовая редакция.", 409)
    for row in rows:
        part = require(session, Product, row.product_id, "Компонент")
        category = require(session, ProductClass, part.class_id, "Класс изделия")
        if category.is_assembly != (row.use_version_id is not None):
            raise DomainError(f"Неверная редакция узла в строке {row.num}.", 409)
        if row.use_version_id is not None:
            child = require(session, Version, row.use_version_id, "Редакция узла")
            if child.product_id != part.id or (child.status != "released" and child.id not in group):
                raise DomainError(f"Не выпущена подходящая редакция узла в строке {row.num}.", 409)
    check_cycles(session, version)


def expanded_rows(session, version, amount):
    catalog = {
        pid: (name, unit) for pid, name, unit in session.execute(
            select(Product.id, Product.name, Unit.symbol).join(Unit)
        )
    }
    return [ExpandedRow(
        path=list(path), product_id=row.product_id, use_version_id=row.use_version_id,
        quantity=str(quantity), name=catalog[row.product_id][0], unit=catalog[row.product_id][1],
    ) for row, path, quantity in walk(session, version, amount)]


def class_family(session, class_id):
    if class_id is None:
        return None
    require(session, ProductClass, class_id, "Класс изделия")
    tree = defaultdict(list)
    for row in session.scalars(select(ProductClass)):
        tree[row.parent_id].append(row.id)
    family = set()
    pending = [class_id]
    while pending:
        item = pending.pop()
        if item not in family:
            family.add(item)
            pending.extend(tree[item])
    return family


def summary_rows(session, expanded, class_id=None):
    family = class_family(session, class_id)
    if not expanded:
        return []
    allowed = None if family is None else set(session.scalars(select(Product.id).where(Product.class_id.in_(family))))
    totals = defaultdict(Fraction)
    resources = {}
    for row in expanded:
        if allowed is None or row.product_id in allowed:
            totals[row.product_id] += Fraction(row.quantity)
            resources[row.product_id] = row
    return [SummaryRow(product_id=pid, name=resources[pid].name, unit=resources[pid].unit,
                       quantity=str(quantity)) for pid, quantity in sorted(totals.items())]
