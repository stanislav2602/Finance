from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BudgetItem(BaseModel):
    category_id: int
    limit_amount: Decimal = Field(gt=0, decimal_places=2)

    @field_validator("limit_amount")
    @classmethod
    def round_limit(cls, v: Decimal) -> Decimal:
        return v.quantize(Decimal("0.01"))


class BudgetMonthUpsert(BaseModel):
    year: int = Field(ge=2000, le=2100)
    month: int = Field(ge=1, le=12)
    items: list[BudgetItem]


class BudgetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category_id: int
    category_name: str
    year: int
    month: int
    limit_amount: Decimal