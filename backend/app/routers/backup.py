import json

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.backup import BackupImportResult, BackupPayload, CsvImportResult
from app.services import backup as backup_service
from app.services import csv_import as csv_import_service

router = APIRouter(tags=["Данные"])


@router.get("/backup/export")
def export_backup(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    # Скачивание JSON-бэкапа данных пользователя
    payload = backup_service.build_backup(db, current_user.id)
    body = payload.model_dump(mode="json")
    filename = "finance-backup.json"
    return Response(
        content=json.dumps(body, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/backup/import", response_model=BackupImportResult)
def import_backup(
    payload: BackupPayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BackupImportResult:
    # Восстановление данных пользователя из JSON
    try:
        return backup_service.import_backup_replace(db, current_user.id, payload)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err


@router.post("/import/csv", response_model=CsvImportResult)
async def import_csv(
    file: UploadFile,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CsvImportResult:
    # Импорт операций из CSV для текущего пользователя
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Нужен файл с расширением .csv")
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Файл больше 5 МБ")
    return csv_import_service.import_transactions_csv(db, current_user.id, raw)