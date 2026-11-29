import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.services.specifications import add_position, copy_version, current_version, expanded_rows, summary_rows, update_position
from backend.services.changes import create_change, release_change
from backend.services.errors import DomainError
from backend.models.base import Base
from backend.models.catalog import Product
from backend.models.changes import ChangeSet
from backend.schemas.changes import ChangeCreate
from backend.database.seed import seed


class CabinetTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        seed(self.db)
        self.db.commit()
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)

    def screw_total(self, version, amount=1):
        summary = summary_rows(self.db, expanded_rows(self.db, version, amount), class_id=4)
        return next(row.quantity for row in summary if row.product_id == 10)

    def modification(self, product_id, designation):
        base = current_version(self.db, product_id)
        product = self.db.get(Product, product_id)
        mod = Product(designation=designation, name=designation, class_id=product.class_id,
                      unit_id=product.unit_id, base_product_id=product_id)
        self.db.add(mod)
        self.db.flush()
        return copy_version(self.db, mod.id, base, base_version_id=base.id, inherited=True)

    def test_expansion_and_exact_quantities(self):
        cabinet = current_version(self.db, 1)
        expanded = expanded_rows(self.db, cabinet, 1)
        self.assertEqual(len(expanded), 30)
        self.assertEqual(max(len(row.path) for row in expanded), 3)
        self.assertEqual([row.path for row in expanded if row.product_id == 10], [[4, 2], [9]])
        self.assertEqual(self.screw_total(cabinet), "40")
        self.assertEqual(self.screw_total(cabinet, amount=2), "80")
        shelf = self.modification(5, "ПОЛКА-ДРОБЬ")
        update_position(self.db, shelf, 2, {"quantity": 2, "for_quantity": 3})
        self.assertEqual(self.screw_total(shelf), "2/3")

    def test_release_group_preserves_history_and_updates_modifications(self):
        cabinet = current_version(self.db, 1)
        shelf = current_version(self.db, 5)

        shelf_mod = self.modification(5, "01030000-01")
        add_position(self.db, shelf_mod, {"product_id": 14, "quantity": 2})
        shelf_mod.status = "released"
        cabinet_mod = self.modification(1, "ШК-01")
        update_position(self.db, cabinet_mod, 4, {"product_id": shelf_mod.product_id, "quantity": 4})
        cabinet_mod.status = "released"
        self.assertEqual(self.screw_total(cabinet_mod), "44")

        change = create_change(self.db, ChangeCreate(
            source_version_id=shelf.id, code="ИЗМ-001", reason="Усиление крепления", author="Тест",
            edits=[{"op": "update", "num": 2, "fields": {"quantity": 6}}],
        ))
        self.assertEqual(len(change.items), 4)
        self.assertEqual(current_version(self.db, 1).id, cabinet.id)
        self.assertEqual(self.screw_total(cabinet), "40")

        group = self.db.get(ChangeSet, change.id)
        self.assertEqual(release_change(self.db, group).status, "released")
        self.assertEqual(self.screw_total(current_version(self.db, 1)), "46")
        self.assertEqual(self.screw_total(current_version(self.db, cabinet_mod.product_id)), "52")
        self.assertEqual(self.screw_total(cabinet), "40")
        with self.assertRaises(DomainError):
            release_change(self.db, group)
