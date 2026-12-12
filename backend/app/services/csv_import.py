import csv
import datetime
import io
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.category import Category, CategoryKind
from app.models.transaction import Transaction, TransactionType
from app.schemas.backup import CsvImportResult

HEADER_MAP = {
    "date": "date",
    "дата": "date",
    "amount": "amount",
    "сумма": "amount",
    "type": "type",
    "тип": "type",
    "category": "category",
    "категория": "category",
    "note": "note",
    "комментарий": "note",
    "comment": "note",
}


def _normalize_header(name: str) -> str | None:
    # Приведение заголовка колонки к внутреннему имени
    key = name.strip().lower().replace("\ufeff", "")
    return HEADER_MAP.get(key)


def _parse_date(raw: str) -> datetime.date:
    # Разбор даты из ISO или DD.MM.YYYY
    raw = raw.strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"непонятный формат даты: {raw}")


def _parse_amount(raw: str) -> Decimal:
    # Разбор суммы с запятой или точкой
    cleaned = raw.strip().replace(" ", "").replace(",", ".")
    value = Decimal(cleaned)
    if value <= 0:
        raise ValueError("сумма должна быть больше нуля")
    return value.quantize(Decimal("0.01"))


def _parse_type(raw: str) -> TransactionType:
    # Разбор типа операции на русском или английском
    v = raw.strip().lower()
    if v in ("income", "доход", "приход", "+"):
        return TransactionType.income
    if v in ("expense", "расход", "трата", "-"):
        return TransactionType.expense
    raise ValueError(f"непонятный тип: {raw}")


def _find_category(db: Session, user_id: int, name: str, tx_type: TransactionType) -> Category | None:
    # Поиск категории пользователя по имени и типу
    kind = CategoryKind.income if tx_type == TransactionType.income else CategoryKind.expense
    return db.scalar(
        select(Category).where(
            Category.user_id == user_id, Category.name == name.strip(), Category.kind == kind
        )
    )


def import_transactions_csv(
    db: Session, user_id: int, file_bytes: bytes, encoding: str = "utf-8"
) -> CsvImportResult:
    # Импорт операций из CSV-файла
    text = file_bytes.decode(encoding, errors="replace")
    sample = text[:2048]
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","

    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    try:
        raw_headers = next(reader)
    except StopIteration:
        return CsvImportResult(imported=0, skipped=0, errors=["Файл пустой"])

    col_index: dict[str, int] = {}
    for idx, h in enumerate(raw_headers):
        mapped = _normalize_header(h)
        if mapped:
            col_index[mapped] = idx

    required = ("date", "amount", "type", "category")
    missing = [r for r in required if r not in col_index]
    if missing:
        return CsvImportResult(
            imported=0,
            skipped=0,
            errors=[f"Нет колонок: {', '.join(missing)}. Нужны: дата, сумма, тип, категория"],
        )

    imported = 0
    skipped = 0
    errors: list[str] = []

    for line_no, row in enumerate(reader, start=2):
        if not row or all(not cell.strip() for cell in row):
            continue
        try:
            date = _parse_date(row[col_index["date"]])
            amount = _parse_amount(row[col_index["amount"]])
            tx_type = _parse_type(row[col_index["type"]])
            cat_name = row[col_index["category"]].strip()
            note = None
            if "note" in col_index and col_index["note"] < len(row):
                note_val = row[col_index["note"]].strip()
                note = note_val or None

            category = _find_category(db, user_id, cat_name, tx_type)
            if category is None:
                raise ValueError(f"категория «{cat_name}» не найдена для типа {tx_type.value}")

            db.add(
                Transaction(
                    user_id=user_id,
                    amount=amount,
                    type=tx_type,
                    date=date,
                    category_id=category.id,
                    note=note,
                )
            )
            imported += 1
        except (ValueError, KeyError, InvalidOperation) as err:
            skipped += 1
            errors.append(f"Строка {line_no}: {err}")

    if imported:
        db.commit()
    else:
        db.rollback()

    return CsvImportResult(imported=imported, skipped=skipped, errors=errors[:20])