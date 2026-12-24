from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# 1. Подключаемся к SQLite (файл todo.db создастся сам)
SQLALCHEMY_DATABASE_URL = "sqlite:///./todo.db"

# 2. Создаем движок (engine) — он управляет соединением с БД
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}  # Нужно для SQLite
)

# 3. Фабрика сессий (каждая сессия — это один "разговор" с БД)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 4. Базовый класс для моделей
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()