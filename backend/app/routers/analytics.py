from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.analytics import BudgetStatusItem, CategoryExpenseShare, MonthSummary, MonthTrendPoint
from app.services import analytics as analytics_service

router = APIRouter(prefix="/analytics", tags=["Аналитика"])


@router.get("/summary", response_model=MonthSummary)
def summary(
    year: int = Query(ge=2000, le=2100),
    month: int = Query(ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MonthSummary:
    # Сводка доходов, расходов и остатка за месяц
    return analytics_service.month_summary(db, current_user.id, year, month)


@router.get("/expenses-by-category", response_model=list[CategoryExpenseShare])
def expenses_by_category(
    year: int = Query(ge=2000, le=2100),
    month: int = Query(ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[CategoryExpenseShare]:
    # Доли расходов по категориям за месяц
    return analytics_service.expenses_by_category(db, current_user.id, year, month)


@router.get("/budget-status", response_model=list[BudgetStatusItem])
def budget_status(
    year: int = Query(ge=2000, le=2100),
    month: int = Query(ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[BudgetStatusItem]:
    # Факт против лимита бюджета по категориям
    return analytics_service.budget_status(db, current_user.id, year, month)


@router.get("/trends", response_model=list[MonthTrendPoint])
def trends(
    months: int = Query(default=6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[MonthTrendPoint]:
    # Доходы и расходы по месяцам для графика тренда
    return analytics_service.expense_trends(db, current_user.id, months=months)