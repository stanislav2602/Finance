import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.category import CategoryKind
from app.models.transaction import TransactionType

BACKUP_VERSION = 1


class BackupCategoryItem(BaseModel):
    name: str
    kind: CategoryKind
    color: str


class BackupTransactionItem(BaseModel):
    amount: Decimal
    type: TransactionType
    date: datetime.date
    category_name: str
    category_kind: CategoryKind
    note: str | None = None


class BackupBudgetItem(BaseModel):
    category_name: str
    year: int
    month: int = Field(ge=1, le=12)
    limit_amount: Decimal


class BackupPayload(BaseModel):
    version: int = BACKUP_VERSION
    exported_at: datetime.datetime | None = None
    categories: list[BackupCategoryItem]
    transactions: list[BackupTransactionItem]
    budgets: list[BackupBudgetItem]


class BackupImportResult(BaseModel):
    categories: int
    transactions: int
    budgets: int


class CsvImportResult(BaseModel):
    imported: int
    skipped: int
    errors: list[str]