import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import get_current_user
from app.models.category import Category
from app.models.transaction import Transaction, TransactionType
from app.models.user import User
from app.schemas.transaction import TransactionCreate, TransactionRead, TransactionUpdate

router = APIRouter(prefix="/transactions", tags=["Операции"])


def _validate_category_match(category: Category, tx_type) -> None:
    # Проверка совпадения типа операции и категории
    if category.kind.value != tx_type.value:
        raise HTTPException(
            status_code=400,
            detail="Категория не подходит для выбранного типа операции",
        )


def _get_user_category(db: Session, category_id: int, user_id: int) -> Category | None:
    # Категория, принадлежащая пользователю
    return db.scalar(
        select(Category).where(Category.id == category_id, Category.user_id == user_id)
    )


def _to_read(tx: Transaction) -> TransactionRead:
    # ORM-модель операции в ответ API
    return TransactionRead(
        id=tx.id,
        amount=tx.amount,
        type=tx.type,
        date=tx.date,
        category_id=tx.category_id,
        note=tx.note,
        category_name=tx.category.name if tx.category else None,
    )


@router.get("", response_model=list[TransactionRead])
def list_transactions(
    date_from: datetime.date | None = Query(default=None, alias="from"),
    date_to: datetime.date | None = Query(default=None, alias="to"),
    category_id: int | None = None,
    type: TransactionType | None = Query(default=None, description="Доход или расход"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[TransactionRead]:
    # Список операций текущего пользователя
    stmt = (
        select(Transaction)
        .options(joinedload(Transaction.category))
        .where(Transaction.user_id == current_user.id)
        .order_by(Transaction.date.desc(), Transaction.id.desc())
    )
    if date_from is not None:
        stmt = stmt.where(Transaction.date >= date_from)
    if date_to is not None:
        stmt = stmt.where(Transaction.date <= date_to)
    if category_id is not None:
        stmt = stmt.where(Transaction.category_id == category_id)
    if type is not None:
        stmt = stmt.where(Transaction.type == type)
    rows = db.scalars(stmt).unique().all()
    return [_to_read(tx) for tx in rows]


@router.post("", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TransactionRead:
    # Создание операции
    category = _get_user_category(db, payload.category_id, current_user.id)
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    _validate_category_match(category, payload.type)
    tx = Transaction(user_id=current_user.id, **payload.model_dump())
    db.add(tx)
    db.commit()
    db.refresh(tx)
    tx = db.scalar(
        select(Transaction)
        .options(joinedload(Transaction.category))
        .where(Transaction.id == tx.id, Transaction.user_id == current_user.id)
    )
    assert tx is not None
    return _to_read(tx)


@router.patch("/{transaction_id}", response_model=TransactionRead)
def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TransactionRead:
    # Обновление операции
    tx = db.scalar(
        select(Transaction)
        .options(joinedload(Transaction.category))
        .where(Transaction.id == transaction_id, Transaction.user_id == current_user.id)
    )
    if tx is None:
        raise HTTPException(status_code=404, detail="Операция не найдена")
    data = payload.model_dump(exclude_unset=True)
    new_type = data.get("type", tx.type)
    new_category_id = data.get("category_id", tx.category_id)
    category = _get_user_category(db, new_category_id, current_user.id)
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    _validate_category_match(category, new_type)
    for key, value in data.items():
        setattr(tx, key, value)
    db.commit()
    db.refresh(tx)
    return _to_read(tx)


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    # Удаление операции
    tx = db.scalar(
        select(Transaction).where(
            Transaction.id == transaction_id, Transaction.user_id == current_user.id
        )
    )
    if tx is None:
        raise HTTPException(status_code=404, detail="Операция не найдена")
    db.delete(tx)
    db.commit()