from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List

from . import models, schemas, crud
from .database import SessionLocal, engine, Base

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Order Service API", version="1.0.0")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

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

@app.get("/orders/{order_id}/items/", response_model=List[schemas.OrderItem])
def get_order_items(order_id: int, db: Session = Depends(get_db)):
    """Получить все позиции заказа"""
    return crud.get_order_items(db, order_id)