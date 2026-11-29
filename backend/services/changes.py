from sqlalchemy import func, select

from backend.services.specifications import (
    add_position, copy_version, current_version, positions, require, snapshot, update_position, validate_version,
)
from backend.services.errors import DomainError
from backend.models.changes import ChangeItem, ChangeSet
from backend.models.specifications import Position, Version
from backend.schemas.changes import ChangeDetail, ChangeRead, DeleteEdit, InsertEdit


def journal(session, change):
    items = session.scalars(select(ChangeItem).where(ChangeItem.change_id == change.id).order_by(
        ChangeItem.old_version_id != change.source_version_id, ChangeItem.old_version_id,
    )).all()
    return ChangeDetail(**ChangeRead.model_validate(change).model_dump(), items=items)


def apply_edits(session, version, edits):
    for edit in edits:
        if isinstance(edit, InsertEdit):
            add_position(session, version, edit.position.model_dump())
        elif isinstance(edit, DeleteEdit):
            session.delete(require(session, Position, (version.id, edit.num), "Строка спецификации"))
            session.flush()
        else:
            update_position(session, version, edit.num, edit.fields.model_dump(exclude_unset=True))


def inherit_changes(session, target, old_base_id, new_base_id):
    old_numbers = {row.num for row in positions(session, old_base_id)}
    replacement = {row["num"]: row for row in snapshot(session, new_base_id)}
    current = {row.num: row for row in positions(session, target.id)}
    for num in old_numbers | replacement.keys():
        row = current.get(num)
        if row is not None and not row.is_base:
            continue
        if row is None and num in old_numbers:
            continue  # A locally deleted inherited row stays deleted.
        if num not in replacement:
            session.delete(row)
            continue
        fields = {**replacement[num], "is_base": True}
        if row is None:
            session.add(Position(version_id=target.id, **fields))
        else:
            for field, value in fields.items():
                setattr(row, field, value)
    target.base_version_id = new_base_id
    session.flush()


def create_change(session, data):
    source = require(session, Version, data.source_version_id, "Редакция")
    if current_version(session, source.product_id) != source:
        raise DomainError("Изменение формируется из текущей выпущенной редакции.", 409)
    change = ChangeSet(code=data.code, reason=data.reason, author=data.author, source_version_id=source.id)
    session.add(change)
    session.flush()

    revisions = select(Version.product_id, func.max(Version.revision).label("revision")).where(
        Version.status == "released",
    ).group_by(Version.product_id).subquery()
    heads = {row.id: row for row in session.scalars(select(Version).join(revisions, (
        (Version.product_id == revisions.c.product_id) & (Version.revision == revisions.c.revision)
    )))}
    dependencies = {vid: {row.base_version_id} - {None} for vid, row in heads.items()}
    for vid, child_id in session.execute(select(Position.version_id, Position.use_version_id).where(
        Position.version_id.in_(heads), Position.use_version_id.is_not(None),
    )):
        dependencies[vid].add(child_id)

    affected = {source.id}
    while True:
        dependents = {vid for vid, links in dependencies.items() if links & affected} - affected
        if not dependents:
            break
        affected.update(dependents)

    replacements = {}
    pending = affected.copy()
    while pending:
        ready = sorted(vid for vid in pending if not dependencies[vid] & pending)
        if not ready:
            raise DomainError("Обнаружен цикл зависимых редакций.", 409)
        for vid in ready:
            old = heads[vid]
            draft = copy_version(session, old.product_id, old, base_version_id=old.base_version_id, note=old.note)
            if vid == source.id:
                apply_edits(session, draft, data.edits)
                if snapshot(session, vid) == snapshot(session, draft.id):
                    raise DomainError("Изменение должно менять состав.")
            if old.base_version_id in replacements:
                inherit_changes(session, draft, old.base_version_id, replacements[old.base_version_id].id)
            replacements[vid] = draft
        pending.difference_update(ready)

    group = {draft.id for draft in replacements.values()}
    for vid, draft in replacements.items():
        for row in positions(session, draft.id):
            if row.use_version_id in replacements:
                row.use_version_id = replacements[row.use_version_id].id
        session.add(ChangeItem(change_id=change.id, old_version_id=vid, new_version_id=draft.id,
                               role="main" if vid == source.id else "dependent", before=snapshot(session, vid),
                               after=snapshot(session, draft.id)))
    for draft in replacements.values():
        validate_version(session, draft, group)
    return journal(session, change)


def release_change(session, change):
    if change.status != "draft":
        raise DomainError("Эта группа уже выпущена.", 409)
    items = journal(session, change).items
    group = {item.new_version_id for item in items}
    drafts = []
    for item in items:
        draft = require(session, Version, item.new_version_id, "Черновик")
        current = current_version(session, draft.product_id)
        if current is None or current.id != item.old_version_id:
            raise DomainError("Исходная редакция изменилась. Сформируйте новую группу.", 409)
        if draft.status != "draft" or draft.previous_version_id != current.id:
            raise DomainError("Нарушена история редакций группы.", 409)
        validate_version(session, draft, group)
        if snapshot(session, draft.id) != [row.model_dump() for row in item.after]:
            raise DomainError("Состав черновика расходится с журналом изменений.", 409)
        drafts.append(draft)
    for draft in drafts:
        draft.status = "released"
    change.status = "released"
    session.flush()
    return journal(session, change)
