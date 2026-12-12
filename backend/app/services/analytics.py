import calendar
import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.budget import Budget
from app.models.category import Category, CategoryKind
from app.models.transaction import Transaction, TransactionType
from app.schemas.analytics import (
    BudgetStatusItem,
    CategoryExpenseShare,
    MonthSummary,
    MonthTrendPoint,
)

MONTH_NAMES_RU = (
    "янв",
    "фев",
    "мар",
    "апр",
    "май",
    "июн",
    "июл",
    "авг",
    "сен",
    "окт",
    "ноя",
    "дек",
)


def _month_bounds(year: int, month: int) -> tuple[datetime.date, datetime.date]:
    # Первая и последняя дата календарного месяца
    last = calendar.monthrange(year, month)[1]
    return datetime.date(year, month, 1), datetime.date(year, month, last)


def month_summary(db: Session, user_id: int, year: int, month: int) -> MonthSummary:
    # Подсчёт дохода, расхода и остатка за месяц
    start, end = _month_bounds(year, month)
    income = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == TransactionType.income,
            Transaction.date >= start,
            Transaction.date <= end,
        )
    ) or Decimal("0")
    expense = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == TransactionType.expense,
            Transaction.date >= start,
            Transaction.date <= end,
        )
    ) or Decimal("0")
    income_d = Decimal(income).quantize(Decimal("0.01"))
    expense_d = Decimal(expense).quantize(Decimal("0.01"))
    balance = Decimal(income - expense).quantize(Decimal("0.01"))
    savings_rate = None
    if income_d > 0:
        savings_rate = round(float((balance / income_d) * 100), 1)
    return MonthSummary(
        year=year,
        month=month,
        total_income=income_d,
        total_expense=expense_d,
        balance=balance,
        savings_rate=savings_rate,
    )


def expenses_by_category(db: Session, user_id: int, year: int, month: int) -> list[CategoryExpenseShare]:
    # Суммы и доли расходов по категориям
    start, end = _month_bounds(year, month)
    rows = db.execute(
        select(
            Category.id,
            Category.name,
            Category.color,
            func.coalesce(func.sum(Transaction.amount), 0).label("amount"),
        )
        .join(Transaction, Transaction.category_id == Category.id)
        .where(
            Category.user_id == user_id,
            Transaction.user_id == user_id,
            Transaction.type == TransactionType.expense,
            Transaction.date >= start,
            Transaction.date <= end,
        )
        .group_by(Category.id)
        .order_by(func.sum(Transaction.amount).desc())
    ).all()
    total = sum((Decimal(r.amount) for r in rows), Decimal("0"))
    if total == 0:
        return []
    return [
        CategoryExpenseShare(
            category_id=r.id,
            name=r.name,
            amount=Decimal(r.amount).quantize(Decimal("0.01")),
            percent=float((Decimal(r.amount) / total) * 100),
            color=r.color,
        )
        for r in rows
    ]


def budget_status(db: Session, user_id: int, year: int, month: int) -> list[BudgetStatusItem]:
    # Сравнение потраченного с лимитом бюджета
    start, end = _month_bounds(year, month)
    expense_categories = db.scalars(
        select(Category)
        .where(Category.user_id == user_id, Category.kind == CategoryKind.expense)
        .order_by(Category.name)
    ).all()
    budgets = {
        b.category_id: b
        for b in db.scalars(
            select(Budget).where(
                Budget.user_id == user_id, Budget.year == year, Budget.month == month
            )
        ).all()
    }
    spent_map: dict[int, Decimal] = {}
    spent_rows = db.execute(
        select(Transaction.category_id, func.coalesce(func.sum(Transaction.amount), 0))
        .where(
            Transaction.user_id == user_id,
            Transaction.type == TransactionType.expense,
            Transaction.date >= start,
            Transaction.date <= end,
        )
        .group_by(Transaction.category_id)
    ).all()
    for cid, amt in spent_rows:
        spent_map[cid] = Decimal(amt).quantize(Decimal("0.01"))

    items: list[BudgetStatusItem] = []
    for cat in expense_categories:
        spent = spent_map.get(cat.id, Decimal("0"))
        budget = budgets.get(cat.id)
        limit = budget.limit_amount if budget else None
        remaining = None
        percent_used = None
        over = False
        if limit is not None:
            remaining = (limit - spent).quantize(Decimal("0.01"))
            percent_used = float((spent / limit) * 100) if limit > 0 else 0.0
            over = spent > limit
        items.append(
            BudgetStatusItem(
                category_id=cat.id,
                category_name=cat.name,
                color=cat.color,
                limit_amount=limit,
                spent=spent,
                remaining=remaining,
                percent_used=percent_used,
                over_budget=over,
            )
        )
    items.sort(key=lambda x: x.spent, reverse=True)
    return items


def expense_trends(
    db: Session, user_id: int, months: int = 6, anchor: datetime.date | None = None
) -> list[MonthTrendPoint]:
    # Точки графика доходов и расходов за несколько месяцев
    anchor = anchor or datetime.date.today()
    y, m = anchor.year, anchor.month
    points: list[MonthTrendPoint] = []
    for _ in range(months):
        summary = month_summary(db, user_id, y, m)
        points.append(
            MonthTrendPoint(
                year=y,
                month=m,
                label=f"{MONTH_NAMES_RU[m - 1]} {y}",
                total_income=summary.total_income,
                total_expense=summary.total_expense,
            )
        )
        m -= 1
        if m < 1:
            m = 12
            y -= 1
    points.reverse()
    return points