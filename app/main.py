import json
import os
import os
from pathlib import Path
from typing import List

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import File as FileModel
from .models import FileAnalysis
from .schemas import AnalysisResult, FileListItem


BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = Path(os.getenv("STORAGE_DIR") or (BASE_DIR / "storage"))

app = FastAPI(title="Document Storage Service")


def ensure_storage():
    """Создаёт директорию для хранения файлов при старте приложения."""
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)


def init_db():
    """Инициализация схемы БД."""
    Base.metadata.create_all(bind=engine)


@app.on_event("startup")
def startup_event():
    ensure_storage()
    init_db()


def resolve_next_version(db: Session, filename: str) -> int:
    """Определяет следующую версию для файла с тем же именем."""
    latest = (
        db.query(FileModel)
        .filter(FileModel.original_name == filename)
        .order_by(FileModel.version.desc())
        .first()
    )
    if latest:
        return latest.version + 1
    return 1


def mock_ai_analyze(payload: dict) -> str:
    """Фейковый AI-анализ для имитации ответа модели."""
    size = payload.get("file_size", 0)
    version = payload.get("version", 1)
    size_note = "относительно небольшой" if size < 5_000_000 else "довольно объёмный"
    version_note = "новое изменение выглядит незначительным" if version <= 2 else "файл активно менялся"
    return f"Файл {size_note}, {version_note}."


@app.post("/files/upload")
async def upload_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Имя файла отсутствует.")

    next_version = resolve_next_version(db, file.filename)
    saved_name = f"{next_version}_{file.filename}"
    destination = STORAGE_DIR / saved_name

    content = await file.read()
    try:
        with open(destination, "wb") as buffer:
            buffer.write(content)
    except OSError as exc:
        raise HTTPException(status_code=500, detail="Не удалось сохранить файл.") from exc

    size = len(content)
    extension = Path(file.filename).suffix.lstrip(".") or None

    db_file = FileModel(
        original_name=file.filename,
        version=next_version,
        path=str(destination),
        size=size,
        extension=extension,
        uploaded_by=1,
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)

    return {
        "id": db_file.id,
        "name": db_file.original_name,
        "version": db_file.version,
        "uploaded_at": db_file.uploaded_at,
        "size": db_file.size,
        "path": db_file.path,
    }


@app.get("/files", response_model=List[FileListItem])
def list_files(db: Session = Depends(get_db)):
    files = db.query(FileModel).order_by(FileModel.uploaded_at.desc()).all()
    return [
        FileListItem(
            id=item.id,
            name=item.original_name,
            version=item.version,
            uploaded_at=item.uploaded_at,
            size=item.size,
        )
        for item in files
    ]


@app.post("/files/{file_id}/analyze", response_model=AnalysisResult)
def analyze_file(file_id: int, db: Session = Depends(get_db)):
    record = db.query(FileModel).filter(FileModel.id == file_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Файл не найден.")

    payload = {
        "file_name": record.original_name,
        "file_size": record.size,
        "version": record.version,
        "extension": record.extension,
        "uploaded_at": record.uploaded_at.isoformat(),
    }
    ai_result = mock_ai_analyze(payload)

    analysis = FileAnalysis(
        file_id=record.id,
        payload=payload,
        result_text=ai_result,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    return analysis


@app.get("/files/{file_id}/analysis", response_model=AnalysisResult)
def get_analysis(file_id: int, db: Session = Depends(get_db)):
    analysis = (
        db.query(FileAnalysis)
        .filter(FileAnalysis.file_id == file_id)
        .order_by(FileAnalysis.created_at.desc())
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=404, detail="Анализ для файла не найден.")
    return analysis


@app.get("/")
def healthcheck():
    """Простой healthcheck."""
    return JSONResponse({"status": "ok"})

