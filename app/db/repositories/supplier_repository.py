from sqlalchemy.orm import Session
from app.db.models import Supplier
from typing import List, Optional

class SupplierRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_supplier_by_id(self, supplier_id: int) -> Optional[Supplier]:
        return self.db.query(Supplier).filter(Supplier.id == supplier_id).first()

    def get_all_suppliers(self) -> List[Supplier]:
        return self.db.query(Supplier).all()

    def create_supplier(self, supplier_data: dict) -> Supplier:
        new_supplier = Supplier(**supplier_data)
        self.db.add(new_supplier)
        self.db.commit()
        self.db.refresh(new_supplier)
        return new_supplier

    def update_supplier(self, supplier_id: int, supplier_data: dict) -> Optional[Supplier]:
        supplier = self.get_supplier_by_id(supplier_id)
        if supplier:
            for key, value in supplier_data.items():
                setattr(supplier, key, value)
            self.db.commit()
            self.db.refresh(supplier)
        return supplier

    def delete_supplier(self, supplier_id: int) -> bool:
        supplier = self.get_supplier_by_id(supplier_id)
        if supplier:
            self.db.delete(supplier)
            self.db.commit()
            return True
        return False
