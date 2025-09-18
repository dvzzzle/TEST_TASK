import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db

# Тестовая база данных в памяти
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Фикстура для базы данных
@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

# Фикстура для клиента
@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client

# Тестовые данные
@pytest.fixture
def test_data(db_session):
    from app import models
    
    # Создаем тестового клиента
    customer = models.Customer(name="Test Customer", address="Test Address")
    db_session.add(customer)
    
    # Создаем тестовую категорию
    category = models.Category(name="Test Category")
    db_session.add(category)
    
    # Создаем тестовые товары
    product1 = models.Product(name="Product 1", quantity=10, price=100.0, category_id=1)
    product2 = models.Product(name="Product 2", quantity=5, price=200.0, category_id=1)
    db_session.add_all([product1, product2])
    
    # Создаем тестовый заказ
    order = models.Order(customer_id=1)
    db_session.add(order)
    
    db_session.commit()
    return {"customer_id": 1, "order_id": 1, "product1_id": 1, "product2_id": 2}

def test_add_item_to_order_success(client, test_data):
    """Тест успешного добавления товара в заказ"""
    response = client.post(
        f"/orders/{test_data['order_id']}/items/",
        json={"product_id": test_data['product1_id'], "quantity": 2}
    )
    assert response.status_code == 200
    assert response.json()["product_id"] == test_data['product1_id']
    assert response.json()["quantity"] == 2

def test_add_item_to_order_insufficient_stock(client, test_data):
    """Тест ошибки при недостатке товара"""
    response = client.post(
        f"/orders/{test_data['order_id']}/items/",
        json={"product_id": test_data['product1_id'], "quantity": 100}
    )
    assert response.status_code == 400
    assert "Not enough stock" in response.json()["detail"]

def test_add_item_to_order_update_existing(client, test_data):
    """Тест увеличения количества существующего товара"""
    # Первое добавление
    client.post(
        f"/orders/{test_data['order_id']}/items/",
        json={"product_id": test_data['product1_id'], "quantity": 2}
    )
    
    # Второе добавление того же товара
    response = client.post(
        f"/orders/{test_data['order_id']}/items/",
        json={"product_id": test_data['product1_id'], "quantity": 3}
    )
    
    assert response.status_code == 200
    assert response.json()["quantity"] == 5  # 2 + 3

def test_get_order_items(client, test_data):
    """Тест получения позиций заказа"""
    # Добавляем товары
    client.post(f"/orders/{test_data['order_id']}/items/", json={"product_id": 1, "quantity": 2})
    client.post(f"/orders/{test_data['order_id']}/items/", json={"product_id": 2, "quantity": 1})
    
    # Получаем позиции
    response = client.get(f"/orders/{test_data['order_id']}/items/")
    
    assert response.status_code == 200
    assert len(response.json()) == 2