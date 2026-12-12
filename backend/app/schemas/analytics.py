from decimal import Decimal

from pydantic import BaseModel


class MonthSummary(BaseModel):
    year: int
    month: int
    total_income: Decimal
    total_expense: Decimal
    balance: Decimal
    savings_rate: float | None = None


class CategoryExpenseShare(BaseModel):
    category_id: int
    name: str
    amount: Decimal
    percent: float
    color: str


class BudgetStatusItem(BaseModel):
    category_id: int
    category_name: str
    color: str
    limit_amount: Decimal | None
    spent: Decimal
    remaining: Decimal | None
    percent_used: float | None
    over_budget: bool


class MonthTrendPoint(BaseModel):
    year: int
    month: int
    label: str
    total_income: Decimal
    total_expense: Decimal