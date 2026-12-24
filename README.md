# FastAPI To-Do API
## Документация
http://127.0.0.1:8000/docs

REST API для управления задачами с JWT-авторизацией.

## Стек
- Python 3.14
- FastAPI
- SQLAlchemy (SQLite)
- JWT (python-jose)
- Passlib (bcrypt)

## Функциональность
- Регистрация пользователей
- Логин и выдача JWT-токена
- CRUD задач (только своих)
- Автоматическая документация Swagger (/docs)

## Запуск
```bash
pip install "fastapi[standard]" sqlalchemy "python-jose[cryptography]" "passlib[bcrypt]" python-multipart
fastapi dev main.py