import datetime
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.budget import Budget
from app.models.category import Category, CategoryKind
from app.models.transaction import Transaction
from app.schemas.backup import (
    BACKUP_VERSION,
    BackupBudgetItem,
    BackupCategoryItem,
    BackupImportResult,
    BackupPayload,
    BackupTransactionItem,
)


def _category_key(name: str, kind: CategoryKind) -> tuple[str, str]:
    # Ключ для сопоставления категорий по имени и типу
    return (name.strip(), kind.value)


def build_backup(db: Session, user_id: int) -> BackupPayload:
    # Сбор данных пользователя для экспорта
    categories = db.scalars(
        select(Category).where(Category.user_id == user_id).order_by(Category.id)
    ).all()
    cat_by_id = {c.id: c for c in categories}
    txs = db.scalars(
        select(Transaction).where(Transaction.user_id == user_id).order_by(Transaction.date, Transaction.id)
    ).all()
    budgets = db.scalars(
        select(Budget).where(Budget.user_id == user_id).order_by(Budget.year, Budget.month)
    ).all()

    return BackupPayload(
        version=BACKUP_VERSION,
        exported_at=datetime.datetime.now(datetime.UTC),
        categories=[
            BackupCategoryItem(name=c.name, kind=c.kind, color=c.color) for c in categories
        ],
        transactions=[
            BackupTransactionItem(
                amount=tx.amount,
                type=tx.type,
                date=tx.date,
                category_name=cat_by_id[tx.category_id].name,
                category_kind=cat_by_id[tx.category_id].kind,
                note=tx.note,
            )
            for tx in txs
            if tx.category_id in cat_by_id
        ],
        budgets=[
            BackupBudgetItem(
                category_name=cat_by_id[b.category_id].name,
                year=b.year,
                month=b.month,
                limit_amount=b.limit_amount,
            )
            for b in budgets
            if b.category_id in cat_by_id
        ],
    )


def import_backup_replace(db: Session, user_id: int, payload: BackupPayload) -> BackupImportResult:
    # Замена данных пользователя из JSON
    if payload.version != BACKUP_VERSION:
        raise ValueError(f"Неподдерживаемая версия бэкапа: {payload.version}")

    db.execute(delete(Transaction).where(Transaction.user_id == user_id))
    db.execute(delete(Budget).where(Budget.user_id == user_id))
    db.execute(delete(Category).where(Category.user_id == user_id))
    db.flush()

    id_by_key: dict[tuple[str, str], int] = {}
    for item in payload.categories:
        cat = Category(user_id=user_id, name=item.name, kind=item.kind, color=item.color)
        db.add(cat)
        db.flush()
        id_by_key[_category_key(item.name, item.kind)] = cat.id

    budget_count = 0
    for item in payload.budgets:
        cid = id_by_key.get(_category_key(item.category_name, CategoryKind.expense))
        if cid is None:
            continue
        db.add(
            Budget(
                user_id=user_id,
                category_id=cid,
                year=item.year,
                month=item.month,
                limit_amount=item.limit_amount.quantize(Decimal("0.01")),
            )
        )
        budget_count += 1

    tx_count = 0
    for item in payload.transactions:
        cid = id_by_key.get(_category_key(item.category_name, item.category_kind))
        if cid is None:
            continue
        db.add(
            Transaction(
                user_id=user_id,
                amount=item.amount.quantize(Decimal("0.01")),
                type=item.type,
                date=item.date,
                category_id=cid,
                note=item.note,
            )
        )
        tx_count += 1

    db.commit()
    return BackupImportResult(
        categories=len(id_by_key),
        transactions=tx_count,
        budgets=budget_count,
    )