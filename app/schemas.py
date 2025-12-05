from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class FileInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_name: str
    version: int
    size: int
    extension: Optional[str]
    uploaded_at: datetime
    uploaded_by: int

class FileListItem(BaseModel):
    id: int
    name: str
    version: int
    uploaded_at: datetime
    size: int


class AnalysisResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    file_id: int
    payload: Optional[Any]
    result_text: str
    created_at: datetime

