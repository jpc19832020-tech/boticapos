from sqlalchemy.orm import Session, joinedload
from app.db.models import Product, Batch, KardexMovement
from typing import List, Optional
from datetime import datetime, timedelta

class ProductRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_product_by_id(self, product_id: int) -> Optional[Product]:
        return self.db.query(Product).filter(Product.id == product_id).first()

    def get_all_products(self) -> List[Product]:
        return self.db.query(Product).all()

    def get_product_by_barcode(self, barcode: str) -> Optional[Product]:
        return self.db.query(Product).filter(Product.barcode == barcode).first()

    def search_products(self, query: str) -> List[Product]:
        return self.db.query(Product).filter(
            (Product.name.ilike(f'%{query}%')) |
            (Product.sku.ilike(f'%{query}%'))
        ).all()

    def get_batches_for_product(self, product_id: int) -> List[Batch]:
        return self.db.query(Batch).filter(Batch.product_id == product_id).order_by(Batch.expiration_date.asc()).all()

    def find_fefo_batch_for_product(self, product_id: int, quantity: int) -> Optional[Batch]:
        return self.db.query(Batch).filter(
            Batch.product_id == product_id,
            Batch.stock >= quantity
        ).order_by(Batch.expiration_date.asc()).first()

    def create_product(self, product_data: dict) -> Product:
        new_product = Product(**product_data)
        self.db.add(new_product)
        self.db.commit()
        self.db.refresh(new_product)
        return new_product

    def update_product(self, product_id: int, product_data: dict) -> Optional[Product]:
        product = self.get_product_by_id(product_id)
        if product:
            for key, value in product_data.items():
                setattr(product, key, value)
            self.db.commit()
            self.db.refresh(product)
        return product

    def delete_product(self, product_id: int) -> bool:
        product = self.get_product_by_id(product_id)
        if product:
            self.db.delete(product)
            self.db.commit()
            return True
        return False

    def toggle_product_status(self, product_id: int) -> Optional[Product]:
        product = self.get_product_by_id(product_id)
        if product:
            product.is_active = not product.is_active
            self.db.commit()
            self.db.refresh(product)
        return product

    def create_batch_for_product(self, batch_data: dict) -> Batch:
        new_batch = Batch(**batch_data)
        self.db.add(new_batch)
        self.db.commit()
        self.db.refresh(new_batch)
        return new_batch

    def get_batch_by_id(self, batch_id: int) -> Optional[Batch]:
        return self.db.query(Batch).filter(Batch.id == batch_id).first()

    def update_batch(self, batch_id: int, batch_data: dict) -> Optional[Batch]:
        batch = self.get_batch_by_id(batch_id)
        if batch:
            for key, value in batch_data.items():
                setattr(batch, key, value)
            self.db.commit()
            self.db.refresh(batch)
        return batch

    def delete_batch(self, batch_id: int) -> bool:
        batch = self.get_batch_by_id(batch_id)
        if batch:
            self.db.delete(batch)
            self.db.commit()
            return True
        return False

    def get_low_stock_products(self) -> List[Product]:
        # Products where total stock of all batches is less than minimum_stock
        # This requires a join and aggregation, or iterating through products
        # For simplicity, let's iterate for now.
        low_stock_products = []
        for product in self.db.query(Product).options(joinedload(Product.batches)).all():
            total_stock = sum(batch.stock for batch in product.batches)
            if total_stock < product.minimum_stock:
                low_stock_products.append(product)
        return low_stock_products

    def get_expiring_batches(self, days_threshold: int) -> List[Batch]:
        expiration_date_limit = datetime.now() + timedelta(days=days_threshold)
        return self.db.query(Batch).options(joinedload(Batch.product)).filter(
            Batch.expiration_date <= expiration_date_limit
        ).order_by(Batch.expiration_date.asc()).all()

    def get_kardex_for_product(self, product_id: int) -> List[KardexMovement]:
        return (
            self.db.query(KardexMovement)
            .filter(KardexMovement.product_id == product_id)
            .order_by(KardexMovement.movement_date.asc())
            .all()
        )

    
