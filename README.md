# Сервис хранения документов с версиями и базовым AI-анализом

## Стек
- Python 3.11+
- FastAPI
- SQLAlchemy ORM
- SQLite по умолчанию / PostgreSQL через `DATABASE_URL`
- Docker + docker-compose (опционально)

## Запуск локально
```bash
pip install -e '.[dev]'
uvicorn app.main:app --reload
```
Переменные окружения:
- `DATABASE_URL` — например `sqlite:///./app.db` или `postgresql+psycopg://user:pass@host:5432/db`
- `STORAGE_DIR` — путь к директории для файлов (по умолчанию `./storage`)

## Запуск в Docker
Обычный образ:
```bash
docker build -t doc-storage .
docker run -p 8000:8000 -v $(pwd)/storage:/app/storage doc-storage
```

Compose с PostgreSQL:
```bash
docker-compose up --build
```
API будет доступен на `http://localhost:8000`.

## Маршруты
- `POST /files/upload` — загрузка файла, авто-версионирование (v1, v2, ...).
- `GET /files` — список файлов (имя, версия, дата, размер, id).
- `POST /files/{file_id}/analyze` — базовый AI-мок-анализ, сохраняется в БД.
- `GET /files/{file_id}/analysis` — получение последнего результата анализа.
- `GET /` — healthcheck.

## Тесты
```bash
pytest
```

## Структура
- `app/main.py` — FastAPI-приложение, роуты, мок-анализ.
- `app/models.py` — модели SQLAlchemy.
- `app/database.py` — подключение к БД, сессии.
- `app/schemas.py` — Pydantic-схемы.
- `tests/test_app.py` — базовые e2e-тесты API.

