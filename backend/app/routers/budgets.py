from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.budget import Budget
from app.models.category import Category, CategoryKind
from app.models.user import User
from app.schemas.budget import BudgetMonthUpsert, BudgetRead

router = APIRouter(prefix="/budgets", tags=["Бюджет"])


@router.get("", response_model=list[BudgetRead])
def get_budgets_for_month(
    year: int = Query(ge=2000, le=2100),
    month: int = Query(ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[BudgetRead]:
    # Лимиты пользователя на месяц
    rows = db.execute(
        select(Budget, Category.name)
        .join(Category, Category.id == Budget.category_id)
        .where(
            Budget.user_id == current_user.id,
            Budget.year == year,
            Budget.month == month,
        )
        .order_by(Category.name)
    ).all()
    return [
        BudgetRead(
            id=b.id,
            category_id=b.category_id,
            category_name=name,
            year=b.year,
            month=b.month,
            limit_amount=b.limit_amount,
        )
        for b, name in rows
    ]


@router.put("", response_model=list[BudgetRead])
def upsert_budgets(
    payload: BudgetMonthUpsert,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[BudgetRead]:
    # Сохранение лимитов на месяц
    for item in payload.items:
        category = db.scalar(
            select(Category).where(
                Category.id == item.category_id, Category.user_id == current_user.id
            )
        )
        if category is None:
            raise HTTPException(status_code=404, detail=f"Категория {item.category_id} не найдена")
        if category.kind != CategoryKind.expense:
            raise HTTPException(status_code=400, detail="Бюджет можно задать только для категорий расходов")
        existing = db.scalar(
            select(Budget).where(
                Budget.user_id == current_user.id,
                Budget.category_id == item.category_id,
                Budget.year == payload.year,
                Budget.month == payload.month,
            )
        )
        if existing:
            existing.limit_amount = item.limit_amount
        else:
            db.add(
                Budget(
                    user_id=current_user.id,
                    category_id=item.category_id,
                    year=payload.year,
                    month=payload.month,
                    limit_amount=item.limit_amount,
                )
            )
    db.commit()
    return get_budgets_for_month(year=payload.year, month=payload.month, db=db, current_user=current_user)