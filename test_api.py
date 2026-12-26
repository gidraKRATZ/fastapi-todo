import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from main import app
from database import Base, get_db
import models

# Тестовая асинхронная база
SQLALCHEMY_DATABASE_URL = "sqlite+aiosqlite:///./test.db"
engine = create_async_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingAsyncSessionLocal = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

async def override_get_db():
    async with TestingAsyncSessionLocal() as session:
        yield session

app.dependency_overrides[get_db] = override_get_db

@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

@pytest.mark.asyncio
async def test_register_and_login(client):
    r = await client.post("/register", json={"username": "testuser", "password": "123456"})
    assert r.status_code == 200

    r = await client.post("/token", data={"username": "testuser", "password": "123456"})
    assert r.status_code == 200
    assert "access_token" in r.json()

@pytest.mark.asyncio
async def test_create_task_requires_auth(client):
    r = await client.post("/tasks", json={"title": "Задача"})
    assert r.status_code == 401

@pytest.mark.asyncio
async def test_create_and_get_task(client):
    await client.post("/register", json={"username": "user2", "password": "123456"})
    token = (await client.post("/token", data={"username": "user2", "password": "123456"})).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.post("/tasks", json={"title": "Моя задача"}, headers=headers)
    assert r.status_code == 200

    r = await client.get("/tasks", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["title"] == "Моя задача"