from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.orm import sessionmaker, relationship, declarative_base
from sqlalchemy.sql import func
import datetime
from app.core.config import settings

Base = declarative_base()

class Role(Base):
    __tablename__ = 'roles'
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(String, nullable=True)

    users = relationship("User", back_populates="role")

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role_id = Column(Integer, ForeignKey('roles.id'))
    is_active = Column(Boolean, default=True)
    failed_login_attempts = Column(Integer, default=0)
    lockout_until = Column(DateTime, nullable=True)

    role = relationship("Role", back_populates="users")

class Product(Base):
    __tablename__ = 'products'
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    presentation = Column(String, nullable=True)
    concentration = Column(String, nullable=True)
    laboratory = Column(String, nullable=True)
    sku = Column(String, unique=True, nullable=True)
    barcode = Column(String, unique=True, nullable=True)
    price = Column(Float, nullable=False)
    cost = Column(Float, nullable=False)
    margin = Column(Float, nullable=False)
    minimum_stock = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)

    batches = relationship("Batch", back_populates="product")
    sale_items = relationship("SaleItem", back_populates="product")
    purchase_items = relationship("PurchaseItem", back_populates="product")

class Batch(Base):
    __tablename__ = 'batches'
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey('products.id'))
    batch_number = Column(String, nullable=False)
    expiration_date = Column(DateTime, nullable=False)
    stock = Column(Integer, default=0)
    entry_date = Column(DateTime, default=func.now())

    product = relationship("Product", back_populates="batches")
    kardex_movements = relationship("KardexMovement", back_populates="batch")

class Sale(Base):
    __tablename__ = 'sales'
    id = Column(Integer, primary_key=True, index=True)
    sale_date = Column(DateTime, default=func.now())
    total_amount = Column(Float, nullable=False)
    discount_amount = Column(Float, default=0.0)
    final_amount = Column(Float, nullable=False)
    status = Column(String, default="completed", index=True) # completed, cancelled, suspended
    user_id = Column(Integer, ForeignKey('users.id'))
    customer_id = Column(Integer, ForeignKey('customers.id'), nullable=True)

    user = relationship("User")
    customer = relationship("Customer")
    sale_items = relationship("SaleItem", back_populates="sale")
    payments = relationship("Payment", back_populates="sale")

class SaleItem(Base):
    __tablename__ = 'sale_items'
    id = Column(Integer, primary_key=True, index=True)
    sale_id = Column(Integer, ForeignKey('sales.id'))
    product_id = Column(Integer, ForeignKey('products.id'))
    batch_id = Column(Integer, ForeignKey('batches.id'))
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    discount = Column(Float, default=0.0)
    subtotal = Column(Float, nullable=False)

    sale = relationship("Sale", back_populates="sale_items")
    product = relationship("Product", back_populates="sale_items")
    batch = relationship("Batch")

class Payment(Base):
    __tablename__ = 'payments'
    id = Column(Integer, primary_key=True, index=True)
    sale_id = Column(Integer, ForeignKey('sales.id'))
    payment_method = Column(String, nullable=False) # cash, card, yape, plin
    amount = Column(Float, nullable=False)
    payment_date = Column(DateTime, default=func.now())

    sale = relationship("Sale", back_populates="payments")

class CashDrawer(Base):
    __tablename__ = 'cash_drawers'
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    opening_amount = Column(Float, nullable=False)
    closing_amount = Column(Float, nullable=True)
    opening_date = Column(DateTime, default=func.now())
    closing_date = Column(DateTime, nullable=True)
    status = Column(String, default="open") # open, closed

    user = relationship("User")
    cash_movements = relationship("CashMovement", back_populates="cash_drawer")

class CashMovement(Base):
    __tablename__ = 'cash_movements'
    id = Column(Integer, primary_key=True, index=True)
    cash_drawer_id = Column(Integer, ForeignKey('cash_drawers.id'))
    movement_type = Column(String, nullable=False) # income, expense, sale_payment
    amount = Column(Float, nullable=False)
    description = Column(String, nullable=True)
    movement_date = Column(DateTime, default=func.now())

    cash_drawer = relationship("CashDrawer", back_populates="cash_movements")

class Supplier(Base):
    __tablename__ = 'suppliers'
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    contact_person = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    address = Column(String, nullable=True)

    purchases = relationship("Purchase", back_populates="supplier")

class Purchase(Base):
    __tablename__ = 'purchases'
    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey('suppliers.id'))
    purchase_date = Column(DateTime, default=func.now())
    invoice_number = Column(String, unique=True, nullable=True)
    total_amount = Column(Float, nullable=False)

    supplier = relationship("Supplier", back_populates="purchases")
    purchase_items = relationship("PurchaseItem", back_populates="purchase")

class PurchaseItem(Base):
    __tablename__ = 'purchase_items'
    id = Column(Integer, primary_key=True, index=True)
    purchase_id = Column(Integer, ForeignKey('purchases.id'))
    product_id = Column(Integer, ForeignKey('products.id'))
    quantity = Column(Integer, nullable=False)
    cost = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False)

    purchase = relationship("Purchase", back_populates="purchase_items")
    product = relationship("Product", back_populates="purchase_items")

class Customer(Base):
    __tablename__ = 'customers'
    id = Column(Integer, primary_key=True, index=True)
    dni_ruc = Column(String, unique=True, nullable=True)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    address = Column(String, nullable=True)

    sales = relationship("Sale", back_populates="customer")

class AuditLog(Base):
    __tablename__ = 'audit_log'
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    action = Column(String, nullable=False)
    timestamp = Column(DateTime, default=func.now())
    details = Column(Text, nullable=True)

    user = relationship("User")

class KardexMovement(Base):
    __tablename__ = 'kardex_movements'
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey('products.id'))
    batch_id = Column(Integer, ForeignKey('batches.id'), nullable=True)
    movement_type = Column(String, nullable=False) # entry, exit, adjustment
    quantity = Column(Integer, nullable=False)
    stock_after_movement = Column(Integer, nullable=False)
    movement_date = Column(DateTime, default=func.now())
    reference = Column(String, nullable=True) # e.g., Sale ID, Purchase ID, Adjustment reason

    product = relationship("Product")
    batch = relationship("Batch", back_populates="kardex_movements")

class SuspendedSale(Base):
    __tablename__ = 'suspended_sales'
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    customer_id = Column(Integer, ForeignKey('customers.id'), nullable=True)
    suspension_date = Column(DateTime, default=func.now())
    total_amount = Column(Float, nullable=False)
    notes = Column(String, nullable=True)

    user = relationship("User")
    customer = relationship("Customer")
    items = relationship("SuspendedSaleItem", back_populates="suspended_sale")

class SuspendedSaleItem(Base):
    __tablename__ = 'suspended_sale_items'
    id = Column(Integer, primary_key=True, index=True)
    suspended_sale_id = Column(Integer, ForeignKey('suspended_sales.id'))
    product_id = Column(Integer, ForeignKey('products.id'))
    batch_id = Column(Integer, ForeignKey('batches.id'))
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    discount = Column(Float, default=0.0)
    subtotal = Column(Float, nullable=False)

    suspended_sale = relationship("SuspendedSale", back_populates="items")
    product = relationship("Product")
    batch = relationship("Batch")

# Engine and Session factory
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
