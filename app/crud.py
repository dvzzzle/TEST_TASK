from sqlalchemy.orm import Session
from sqlalchemy import select
from . import models, schemas

def add_item_to_order(db: Session, order_id: int, product_id: int, quantity: int):
    # Проверяем существование заказа
    order = db.get(models.Order, order_id)
    if not order:
        raise ValueError("Order not found")
    
    # Проверяем существование товара и наличие
    product = db.get(models.Product, product_id)
    if not product:
        raise ValueError("Product not found")
    
    if product.quantity < quantity:
        raise ValueError(f"Not enough stock. Available: {product.quantity}")
    
    # Проверяем, есть ли уже такой товар в заказе
    existing_item = db.execute(
        select(models.OrderItem)
        .where(models.OrderItem.order_id == order_id)
        .where(models.OrderItem.product_id == product_id)
    ).scalar_one_or_none()
    
    if existing_item:
        # Увеличиваем количество существующей позиции
        existing_item.quantity += quantity
    else:
        # Создаем новую позицию
        existing_item = models.OrderItem(
            order_id=order_id,
            product_id=product_id,
            quantity=quantity,
            price=product.price
        )
        db.add(existing_item)
    
    # Уменьшаем количество товара на складе
    product.quantity -= quantity
    
    db.commit()
    db.refresh(existing_item)
    return existing_item

def get_order_items(db: Session, order_id: int):
    return db.execute(
        select(models.OrderItem)
        .where(models.OrderItem.order_id == order_id)
    ).scalars().all()