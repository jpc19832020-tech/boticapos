from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.models import Base, Role, User, Product, Batch, Customer, Supplier, AuditLog, KardexMovement, Sale, SaleItem, Payment, CashDrawer, CashMovement, Purchase, PurchaseItem
from app.core.config import settings
import bcrypt
import datetime
import random

def seed_data():
    engine = create_engine(settings.DATABASE_URL)
    Base.metadata.bind = engine
    DBSession = sessionmaker(bind=engine)
    session = DBSession()

    # Create roles
    admin_role = Role(name="admin", description="Administrator role with full access")
    seller_role = Role(name="seller", description="Seller role with limited access")
    session.add_all([admin_role, seller_role])
    session.commit()

    # Create admin user
    hashed_password = bcrypt.hashpw("adminpass".encode('utf-8'), bcrypt.gensalt())
    admin_user = User(username="admin", hashed_password=hashed_password.decode('utf-8'), role=admin_role)
    session.add(admin_user)
    session.commit()

    # Create 5 demo seller users
    seller_users = []
    for i in range(1, 6):
        hashed_password = bcrypt.hashpw(f"seller{i}pass".encode('utf-8'), bcrypt.gensalt())
        seller_user = User(username=f"seller{i}", hashed_password=hashed_password.decode('utf-8'), role=seller_role)
        seller_users.append(seller_user)
    session.add_all(seller_users)
    session.commit()

    # Create 3 suppliers
    suppliers = []
    supplier_names = ["Farmacias Unidas", "Distribuidora Salud", "Medicamentos Express"]
    for name in supplier_names:
        supplier = Supplier(name=name, contact_person=f"{name} Contact", phone=f"123-456-789{random.randint(0,9)}", email=f"{name.lower().replace(' ', '')}@example.com", address=f"{name} Address")
        suppliers.append(supplier)
    session.add_all(suppliers)
    session.commit()

    # Create 20 products
    products = []
    product_names = ["Paracetamol 500mg", "Ibuprofeno 400mg", "Amoxicilina 500mg", "Vitamina C 1000mg", "Omeprazol 20mg",
                     "Diclofenaco 50mg", "Loratadina 10mg", "Metformina 850mg", "Atorvastatina 20mg", "Losartan 50mg",
                     "Aspirina 100mg", "Salbutamol 100mcg", "Clonazepam 0.5mg", "Diazepam 5mg", "Sertralina 50mg",
                     "Fluoxetina 20mg", "Levotiroxina 100mcg", "Warfarina 5mg", "Furosemida 40mg", "Ranitidina 150mg"]
    for i, name in enumerate(product_names):
        price = round(random.uniform(5.0, 50.0), 2)
        cost = round(price * random.uniform(0.5, 0.8), 2)
        margin = round((price - cost) / price, 2)
        product = Product(name=name, presentation="Tabletas", concentration="Variable", laboratory="Generico",
                          sku=f"SKU{1000+i}", barcode=f"BAR{1000+i}", price=price, cost=cost, margin=margin,
                          minimum_stock=random.randint(5, 20))
        products.append(product)
    session.add_all(products)
    session.commit()

    # Create 30 batches for the products
    batches = []
    for _ in range(30):
        product = random.choice(products)
        expiration_date = datetime.datetime.now() + datetime.timedelta(days=random.randint(30, 730)) # 1 month to 2 years
        stock = random.randint(50, 500)
        batch = Batch(product=product, batch_number=f"BATCH{random.randint(10000, 99999)}",
                      expiration_date=expiration_date, stock=stock)
        batches.append(batch)
    session.add_all(batches)
    session.commit()

    # Create 50 customers
    customers = []
    for i in range(1, 51):
        customer = Customer(dni_ruc=f"DNI{10000000+i}", name=f"Customer Name {i}",
                            phone=f"9{random.randint(100000000, 999999999)}",
                            email=f"customer{i}@example.com", address=f"Customer Address {i}")
        customers.append(customer)
    session.add_all(customers)
    session.commit()

    session.close()

if __name__ == "__main__":
    seed_data()