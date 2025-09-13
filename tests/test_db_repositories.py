import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.models import Base, Supplier
from app.db.repositories.supplier_repository import SupplierRepository
from app.core.config import settings

@pytest.fixture(scope="function")
def db_session():
    engine = create_engine("sqlite:///:memory:") # Use in-memory SQLite for testing
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(engine)

def test_create_supplier(db_session):
    repo = SupplierRepository(db_session)
    supplier = repo.create_supplier(name="Test Supplier", contact_person="John Doe")
    assert supplier.id is not None
    assert supplier.name == "Test Supplier"
    assert supplier.contact_person == "John Doe"

def test_get_all_suppliers(db_session):
    repo = SupplierRepository(db_session)
    repo.create_supplier(name="Supplier 1")
    repo.create_supplier(name="Supplier 2")
    suppliers = repo.get_all_suppliers()
    assert len(suppliers) == 2
    assert suppliers[0].name == "Supplier 1"
    assert suppliers[1].name == "Supplier 2"

def test_get_supplier_by_id(db_session):
    repo = SupplierRepository(db_session)
    supplier = repo.create_supplier(name="Unique Supplier")
    retrieved_supplier = repo.get_supplier_by_id(supplier.id)
    assert retrieved_supplier.name == "Unique Supplier"

def test_update_supplier(db_session):
    repo = SupplierRepository(db_session)
    supplier = repo.create_supplier(name="Old Name")
    updated_supplier = repo.update_supplier(supplier.id, name="New Name", phone="12345")
    assert updated_supplier.name == "New Name"
    assert updated_supplier.phone == "12345"

def test_delete_supplier(db_session):
    repo = SupplierRepository(db_session)
    supplier = repo.create_supplier(name="To Delete")
    assert repo.delete_supplier(supplier.id) == True
    assert repo.get_supplier_by_id(supplier.id) is None
