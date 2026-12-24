from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
import models
import database

# Создаем таблицы в БД при старте
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="Мой To-Do API")

# Pydantic-схема для валидации
class Task(BaseModel):
    title: str
    done: bool = False

# Зависимость: получаем сессию БД для каждого запроса
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# GET /tasks — все задачи
@app.get("/tasks")
def get_tasks(db: Session = Depends(get_db)):
    return db.query(models.TaskDB).all()

# POST /tasks — создать задачу
@app.post("/tasks")
def create_task(task: Task, db: Session = Depends(get_db)):
    new_task = models.TaskDB(title=task.title, done=task.done)
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return {"message": "Задача создана", "task": new_task}

from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session
import models, database, auth

models.Base.metadata.create_all(bind=database.engine)
app = FastAPI(title="To-Do API с авторизацией")

class Task(BaseModel):
    title: str
    done: bool = False

class UserCreate(BaseModel):
    username: str
    password: str

@app.post("/register")
def register(user: UserCreate, db: Session = Depends(database.get_db)):
    if db.query(models.UserDB).filter(models.UserDB.username == user.username).first():
        raise HTTPException(status_code=400, detail="Пользователь уже существует")
    new_user = models.UserDB(
        username=user.username,
        hashed_password=auth.get_password_hash(user.password)
    )
    db.add(new_user)
    db.commit()
    return {"message": "Пользователь создан"}

@app.post("/token")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(database.get_db)):
    user = db.query(models.UserDB).filter(models.UserDB.username == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    token = auth.create_access_token({"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}

@app.get("/tasks")
def get_tasks(db: Session = Depends(database.get_db), current_user: models.UserDB = Depends(auth.get_current_user)):
    return db.query(models.TaskDB).filter(models.TaskDB.owner_id == current_user.id).all()

@app.post("/tasks")
def create_task(task: Task, db: Session = Depends(database.get_db), current_user: models.UserDB = Depends(auth.get_current_user)):
    new_task = models.TaskDB(title=task.title, done=task.done, owner_id=current_user.id)
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task

@app.put("/tasks/{task_id}")
def update_task(task_id: int, new_task: Task, db: Session = Depends(database.get_db), current_user: models.UserDB = Depends(auth.get_current_user)):
    task = db.query(models.TaskDB).filter(models.TaskDB.id == task_id, models.TaskDB.owner_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    task.title = new_task.title
    task.done = new_task.done
    db.commit()
    db.refresh(task)
    return task

@app.delete("/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(database.get_db), current_user: models.UserDB = Depends(auth.get_current_user)):
    task = db.query(models.TaskDB).filter(models.TaskDB.id == task_id, models.TaskDB.owner_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    db.delete(task)
    db.commit()
    return {"message": "Удалено"}