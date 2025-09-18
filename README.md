Тестовое задание выполнил Гильманшин Георгий Данилович
Задачу считаю выполненной! Результат работы описал ниже:


## Даталогическая схема данных PostgreSQL:
-- Таблица клиентов
CREATE TABLE customers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    address TEXT
);

-- Таблица категорий (Adjacency List pattern)
CREATE TABLE categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    parent_id INTEGER REFERENCES categories(id) ON DELETE SET NULL
);

-- Таблица номенклатуры
CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    price DECIMAL(10, 2) NOT NULL CHECK (price >= 0),
    category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL
);

-- Таблица заказов
CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) DEFAULT 'new'
);

-- Таблица позиций в заказе
CREATE TABLE order_items (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    price DECIMAL(10, 2) NOT NULL CHECK (price >= 0),
    UNIQUE (order_id, product_id)
);

-- Индексы для производительности
CREATE INDEX idx_orders_created_at ON orders(created_at);
CREATE INDEX idx_order_items_order_id ON order_items(order_id);
CREATE INDEX idx_order_items_product_id ON order_items(product_id);
CREATE INDEX idx_products_category_id ON products(category_id);



## SQL запросы по пункту 2:
# 2.1 Сумма товаров по клиентам 
SELECT 
    c.name AS "Наименование клиента",
    COALESCE(SUM(oi.quantity * oi.price), 0) AS "Сумма"
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id
LEFT JOIN order_items oi ON oi.order_id = o.id
GROUP BY c.id, c.name
ORDER BY "Сумма" DESC;

## Cервис по пункту 3
# 2.2 Количество дочерних элементов 1-го уровня
SELECT 
    parent.name AS "Категория",
    COUNT(child.id) AS "Количество дочерних элементов"
FROM categories parent
LEFT JOIN categories child ON child.parent_id = parent.id
GROUP BY parent.id, parent.name
ORDER BY parent.name;

# 2.3.1. Топ-5 самых покупаемых товаров за последний месяц (View)
CREATE OR REPLACE VIEW top_5_products_last_month AS
SELECT 
    p.name AS "Наименование товара",
    COALESCE(parent.name, c.name) AS "Категория 1-го уровня",
    SUM(oi.quantity) AS "Общее количество проданных штук"
FROM order_items oi
JOIN orders o ON o.id = oi.order_id
JOIN products p ON p.id = oi.product_id
LEFT JOIN categories c ON c.id = p.category_id
LEFT JOIN categories parent ON parent.id = c.parent_id
WHERE o.created_at >= DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month')
  AND o.created_at < DATE_TRUNC('month', CURRENT_DATE)
GROUP BY p.id, p.name, COALESCE(parent.name, c.name)
ORDER BY "Общее количество проданных штук" DESC
LIMIT 5;


## 3. Сервис заказа  «Добавление товара в заказ» (REST-API)
Технологический стек:
 - WSL
 - Python 3.11
 - FastAPI
 - SQLAlchemy
 - PostgreSQL
 - Docker + Docker Compose

# Структура проекта
order_service/
├── app/
│   ├── main.py          # FastAPI приложение
│   ├── database.py      # Подключение к БД
│   ├── models.py        # SQLAlchemy модели
│   ├── schemas.py       # Pydantic схемы
│   └── crud.py          # Бизнес-логика
├── tests/
│   └── test_api.py      # Тесты
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md

# Основной эндпоинт
@app.post("/orders/{order_id}/items/", response_model=schemas.OrderItem)
def add_item_to_order(
    order_id: int,
    item: schemas.OrderItemCreate,
    db: Session = Depends(get_db)
):
    """
    Добавить товар в заказ. Если товар уже есть - увеличить количество.
    Возвращает ошибку если товара нет в наличии.
    """
    try:
        return crud.add_item_to_order(db, order_id, item.product_id, item.quantity)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

# Использование АПИ
# Добавить товар в заказ
curl -X POST "http://localhost:8000/orders/1/items/" \
     -H "Content-Type: application/json" \
     -d '{"product_id": 123, "quantity": 2}'

# Ответ при успехе:
{"id": 1, "order_id": 1, "product_id": 123, "quantity": 2, "price": 100.0}

# Ответ при ошибке:
{"detail": "Not enough stock. Available: 5"}