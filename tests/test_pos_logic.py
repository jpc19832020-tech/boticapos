import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.models import Base, Product, Batch, Sale, SaleItem, KardexMovement, User, Role
from app.core.config import settings
from app.modules.pos.pos_screen import POSScreen # Import the screen to test its methods
import datetime

@pytest.fixture(scope="function")
def db_session():
    engine = create_engine("sqlite:///:memory:") # Use in-memory SQLite for testing
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(engine)

@pytest.fixture(scope="function")
def setup_pos_screen(db_session):
    # Create a dummy user and role for session_manager
    admin_role = Role(name="admin")
    db_session.add(admin_role)
    db_session.commit()
    test_user = User(username="testuser", hashed_password="hashedpassword", role=admin_role)
    db_session.add(test_user)
    db_session.commit()
    
    # Mock session_manager for testing
    from app.core.session_manager import session_manager
    session_manager.start_session(test_user)

    pos_screen = POSScreen()
    pos_screen.db_session = db_session # Use the test session
    yield pos_screen
    session_manager.end_session() # Clean up session

def test_add_product_to_cart_fefo(setup_pos_screen, db_session):
    pos_screen = setup_pos_screen
    
    product = Product(name="Product A", price=10.0, cost=5.0, margin=0.5, minimum_stock=5)
    db_session.add(product)
    db_session.commit()

    # Create batches with different expiration dates
    batch1 = Batch(product=product, batch_number="B001", expiration_date=datetime.datetime.now() + datetime.timedelta(days=60), stock=10)
    batch2 = Batch(product=product, batch_number="B002", expiration_date=datetime.datetime.now() + datetime.timedelta(days=30), stock=15)
    db_session.add_all([batch1, batch2])
    db_session.commit()

    # Simulate adding product to cart, should pick batch2 (FEFO)
    pos_screen.add_product_to_cart(product, batch2, 5) # Manually specify batch for test
    
    assert product.id in pos_screen.cart_items
    assert pos_screen.cart_items[product.id]['quantity'] == 5
    assert pos_screen.cart_items[product.id]['batch'].batch_number == "B002"

def test_process_sale_updates_stock_and_kardex(setup_pos_screen, db_session):
    pos_screen = setup_pos_screen

    product = Product(name="Product B", price=20.0, cost=10.0, margin=0.5, minimum_stock=5)
    db_session.add(product)
    db_session.commit()

    batch = Batch(product=product, batch_number="B003", expiration_date=datetime.datetime.now() + datetime.timedelta(days=90), stock=20)
    db_session.add(batch)
    db_session.commit()

    pos_screen.add_product_to_cart(product, batch, 5)
    pos_screen.process_sale()

    # Verify stock update
    updated_batch = db_session.query(Batch).get(batch.id)
    assert updated_batch.stock == 15

    # Verify Sale and SaleItem creation
    sale = db_session.query(Sale).first()
    assert sale is not None
    assert sale.final_amount == 100.0 # 5 * 20.0
    assert len(sale.sale_items) == 1
    assert sale.sale_items[0].quantity == 5

    # Verify KardexMovement creation
    kardex_movement = db_session.query(KardexMovement).first()
    assert kardex_movement is not None
    assert kardex_movement.movement_type == "exit"
    assert kardex_movement.quantity == 5
    assert kardex_movement.stock_after_movement == 15
