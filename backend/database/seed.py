from sqlalchemy import select

from backend.services.specifications import copy_version, validate_version
from backend.models.catalog import Product, ProductClass, Unit
from backend.models.documents import Document, VersionDocument
from backend.models.specifications import Position


# The first 21 positions are the original cabinet specification, in drawing order.
CABINET = [
    (1, "01010000", "Стенка", 2, 1, "А3", 1),
    (None, "01010000-01", "Стенка", 2, 1, None, 1),
    (2, "01020000", "Стенка", 2, 3, "А3", 1),
    (3, "01030000", "Полка", 2, 3, "А3", 1),
    (4, "01040000", "Дверка", 2, 1, "А3", 1),
    (None, "01040000-01", "Дверка", 2, 1, None, 1),
    (5, "01050000", "Цоколь", 2, 1, "А3", 1),
    (6, "01000001", "Стенка ДВП, ГОСТ 4598-96, 842×834×4 мм", 3, 1, "БЧ", 1),
    (7, None, "Винт М6×10, ГОСТ 17475", 4, 28, None, 1),
    (17, None, "Шуруп 4×3, ГОСТ 1145-70", 4, 8, None, 1),
    (18, None, "Шуруп 4×13, ГОСТ 1146-70", 4, 8, None, 1),
    (14, None, "Шуруп 3×3, ГОСТ 1145-80", 4, 36, None, 1),
    (15, None, "Винт 4×20, ГОСТ 17475-80", 4, 4, None, 1),
    (10, None, "Шуруп 3×10, ГОСТ 1145-80", 4, 8, None, 1),
    (8, None, "Стяжка 2.16-В", 5, 14, None, 2),
    (9, None, "Гайка 90.4-А-02", 5, 28, None, 2),
    (12, None, "Полкодержатель 54-Б-03", 5, 12, None, 2),
    (13, None, "Втулка 12.7-А-04", 5, 12, None, 2),
    (19, None, "Петля 312-А", 5, 4, None, 2),
    (16, None, "Ручка-скоба 11-А-0.9", 5, 2, None, 2),
    (11, None, "Опора-наконечник 9.3-Б-01", 5, 4, None, 2),
]


def seed(session):
    if session.scalar(select(Unit.id).limit(1)) is not None:
        return
    session.add_all([Unit(id=1, symbol="шт.", name="Штука"), ProductClass(id=1, name="Изделия")])
    session.flush()
    session.add_all(ProductClass(id=cid, name=name, parent_id=1, is_assembly=cid == 2) for cid, name in [
        (2, "Сборочные единицы"), (3, "Детали"), (4, "Стандартные изделия"),
        (5, "Прочие изделия"), (6, "Материалы"),
    ])
    session.flush()
    session.add(Product(id=1, designation="ПР-35.02.03-ТД-191-20-01000000", name="Шкаф", class_id=2, unit_id=1))
    for pid, (_, code, name, cid, *_) in enumerate(CABINET, 2):
        session.add(Product(id=pid, designation=code, name=name, class_id=cid, unit_id=1))
    for pid, code, name, cid in [(23, "ПН-01", "Панель", 6), (24, "РК-01", "Рейка", 6), (25, "РМ-01", "Рамка полки", 2)]:
        session.add(Product(id=pid, designation=code, name=name, class_id=cid, unit_id=1))
    session.flush()

    cabinet = copy_version(session, 1)
    frame = copy_version(session, 25)
    session.add(Position(version_id=frame.id, num=1, product_id=24, quantity=2))
    validate_version(session, frame)
    frame.status = "released"
    nodes = {}
    for pid in range(2, 9):
        version = copy_version(session, pid)
        nodes[pid] = version.id
        if pid == 5:
            session.add(Position(version_id=version.id, num=1, product_id=25, use_version_id=frame.id, quantity=1))
            session.add(Position(version_id=version.id, num=2, product_id=10, quantity=4))
        else:
            session.add(Position(version_id=version.id, num=1, product_id=23, quantity=1))
        validate_version(session, version)
        version.status = "released"

    for num, (draw_pos, _, _, _, quantity, drawing_format, sheet) in enumerate(CABINET, 1):
        pid = num + 1
        session.add(Position(version_id=cabinet.id, num=num, draw_pos=draw_pos, product_id=pid,
                             use_version_id=nodes.get(pid), quantity=quantity, format=drawing_format, sheet=sheet))
    drawing = Document(designation="ПР-35.02.03-ТД-908-15-01000000 СБ", name="Сборочный чертёж", format="А3")
    session.add(drawing)
    session.flush()
    session.add(VersionDocument(version_id=cabinet.id, document_id=drawing.id, sheet=1))
    validate_version(session, cabinet)
    cabinet.status = "released"
