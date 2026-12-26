import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from main import app
from database import Base, get_db
import models

# Тестовая база данных (в памяти, не трогает todo.db)
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

client = TestClient(app)

def test_register_and_login():
    # Регистрация
    r = client.post("/register", json={"username": "testuser", "password": "123456"})
    assert r.status_code == 200
    assert r.json()["message"] == "Пользователь создан"

    # Логин
    r = client.post("/token", data={"username": "testuser", "password": "123456"})
    assert r.status_code == 200
    assert "access_token" in r.json()

def test_create_task_requires_auth():
    # Без токена — 401
    r = client.post("/tasks", json={"title": "Задача"})
    assert r.status_code == 401

def test_create_and_get_task():
    # Регистрация и логин
    client.post("/register", json={"username": "user2", "password": "123456"})
    token = client.post("/token", data={"username": "user2", "password": "123456"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Создаем задачу
    r = client.post("/tasks", json={"title": "Моя задача"}, headers=headers)
    assert r.status_code == 200
    task_id = r.json()["id"]

    # Получаем список
    r = client.get("/tasks", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["title"] == "Моя задача"