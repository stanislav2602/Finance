from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.category import Category, CategoryKind
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate

router = APIRouter(prefix="/categories", tags=["Категории"])


@router.get("", response_model=list[CategoryRead])
def list_categories(
    kind: CategoryKind | None = Query(default=None, description="Фильтр: доход или расход"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Category]:
    # Список категорий текущего пользователя
    stmt = select(Category).where(Category.user_id == current_user.id).order_by(Category.kind, Category.name)
    if kind is not None:
        stmt = stmt.where(Category.kind == kind)
    return list(db.scalars(stmt).all())


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Category:
    # Создание категории
    category = Category(user_id=current_user.id, **payload.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.patch("/{category_id}", response_model=CategoryRead)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Category:
    # Обновление категории пользователя
    category = db.scalar(
        select(Category).where(Category.id == category_id, Category.user_id == current_user.id)
    )
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(category, key, value)
    db.commit()
    db.refresh(category)
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    # Удаление категории без операций
    category = db.scalar(
        select(Category).where(Category.id == category_id, Category.user_id == current_user.id)
    )
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    has_tx = db.scalar(
        select(Transaction.id).where(
            Transaction.category_id == category_id, Transaction.user_id == current_user.id
        ).limit(1)
    )
    if has_tx is not None:
        raise HTTPException(
            status_code=400,
            detail="Нельзя удалить категорию с существующими операциями",
        )
    db.delete(category)
    db.commit()