from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.ext.declarative import declarative_base

# Настройки подключения к БД
SQLALCHEMY_DATABASE_URL = "postgresql://user:password@db:5432/order_db"

# Для тестирования можно использовать SQLite
# SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

# Создание engine
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    # Для PostgreSQL:
    # pool_size=20, max_overflow=30, pool_timeout=30, pool_recycle=1800,
    
    # Для SQLite:
    connect_args={"check_same_thread": False} if "sqlite" in SQLALCHEMY_DATABASE_URL else {}
)

# Создание сессии
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для моделей
Base = declarative_base()

# Dependency для получения сессии БД
def get_db():
    """
    Генератор сессии БД для использования в зависимостях FastAPI
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """
    Инициализация базы данных - создание таблиц
    """
    Base.metadata.create_all(bind=engine)

def drop_db():
    """
    Удаление всех таблиц (для тестирования)
    """
    Base.metadata.drop_all(bind=engine)