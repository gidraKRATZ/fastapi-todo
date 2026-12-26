from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import models, database, auth

app = FastAPI(title="To-Do API с авторизацией (async)")

class Task(BaseModel):
    title: str
    done: bool = False

class UserCreate(BaseModel):
    username: str
    password: str

# Создаём таблицы при старте (асинхронно)
@app.on_event("startup")
async def startup():
    async with database.engine.begin() as conn:
        await conn.run_sync(models.Base.metadata.create_all)

@app.post("/register")
async def register(user: UserCreate, db: AsyncSession = Depends(database.get_db)):
    result = await db.execute(
        select(models.UserDB).where(models.UserDB.username == user.username)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Пользователь уже существует")
    new_user = models.UserDB(
        username=user.username,
        hashed_password=auth.get_password_hash(user.password)
    )
    db.add(new_user)
    await db.commit()
    return {"message": "Пользователь создан"}

@app.post("/token")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(database.get_db)
):
    result = await db.execute(
        select(models.UserDB).where(models.UserDB.username == form_data.username)
    )
    user = result.scalar_one_or_none()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    token = auth.create_access_token({"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}

@app.get("/tasks")
async def get_tasks(
    db: AsyncSession = Depends(database.get_db),
    current_user: models.UserDB = Depends(auth.get_current_user)
):
    result = await db.execute(
        select(models.TaskDB).where(models.TaskDB.owner_id == current_user.id)
    )
    return result.scalars().all()

@app.post("/tasks")
async def create_task(
    task: Task,
    db: AsyncSession = Depends(database.get_db),
    current_user: models.UserDB = Depends(auth.get_current_user)
):
    new_task = models.TaskDB(title=task.title, done=task.done, owner_id=current_user.id)
    db.add(new_task)
    await db.commit()
    await db.refresh(new_task)
    return new_task

@app.put("/tasks/{task_id}")
async def update_task(
    task_id: int,
    new_task: Task,
    db: AsyncSession = Depends(database.get_db),
    current_user: models.UserDB = Depends(auth.get_current_user)
):
    result = await db.execute(
        select(models.TaskDB).where(
            models.TaskDB.id == task_id,
            models.TaskDB.owner_id == current_user.id
        )
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    task.title = new_task.title
    task.done = new_task.done
    await db.commit()
    await db.refresh(task)
    return task

@app.delete("/tasks/{task_id}")
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(database.get_db),
    current_user: models.UserDB = Depends(auth.get_current_user)
):
    result = await db.execute(
        select(models.TaskDB).where(
            models.TaskDB.id == task_id,
            models.TaskDB.owner_id == current_user.id
        )
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    await db.delete(task)
    await db.commit()
    return {"message": "Удалено"}