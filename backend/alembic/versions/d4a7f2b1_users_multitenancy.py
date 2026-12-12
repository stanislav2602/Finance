"""users and multitenancy

Revision ID: d4a7f2b1_users
Revises: 42e2a5ecefc9
Create Date: 2026-12-08 17:05:00

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d4a7f2b1_users"
down_revision: Union[str, None] = "42e2a5ecefc9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    op.execute(sa.text("DELETE FROM transactions"))
    op.execute(sa.text("DELETE FROM budgets"))
    op.execute(sa.text("DELETE FROM categories"))

    op.drop_constraint("uq_budget_category_month", "budgets", type_="unique")

    op.add_column("categories", sa.Column("user_id", sa.Integer(), nullable=False))
    op.create_foreign_key(
        "fk_categories_user_id", "categories", "users", ["user_id"], ["id"], ondelete="CASCADE"
    )
    op.create_index(op.f("ix_categories_user_id"), "categories", ["user_id"], unique=False)
    op.create_unique_constraint("uq_category_user_name_kind", "categories", ["user_id", "name", "kind"])

    op.add_column("budgets", sa.Column("user_id", sa.Integer(), nullable=False))
    op.create_foreign_key("fk_budgets_user_id", "budgets", "users", ["user_id"], ["id"], ondelete="CASCADE")
    op.create_index(op.f("ix_budgets_user_id"), "budgets", ["user_id"], unique=False)
    op.create_unique_constraint(
        "uq_budget_user_category_month", "budgets", ["user_id", "category_id", "year", "month"]
    )

    op.add_column("transactions", sa.Column("user_id", sa.Integer(), nullable=False))
    op.create_foreign_key(
        "fk_transactions_user_id", "transactions", "users", ["user_id"], ["id"], ondelete="CASCADE"
    )
    op.create_index(op.f("ix_transactions_user_id"), "transactions", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_constraint("fk_transactions_user_id", "transactions", type_="foreignkey")
    op.drop_index(op.f("ix_transactions_user_id"), table_name="transactions")
    op.drop_column("transactions", "user_id")

    op.drop_constraint("uq_budget_user_category_month", "budgets", type_="unique")
    op.drop_constraint("fk_budgets_user_id", "budgets", type_="foreignkey")
    op.drop_index(op.f("ix_budgets_user_id"), table_name="budgets")
    op.drop_column("budgets", "user_id")
    op.create_unique_constraint("uq_budget_category_month", "budgets", ["category_id", "year", "month"])

    op.drop_constraint("uq_category_user_name_kind", "categories", type_="unique")
    op.drop_constraint("fk_categories_user_id", "categories", type_="foreignkey")
    op.drop_index(op.f("ix_categories_user_id"), table_name="categories")
    op.drop_column("categories", "user_id")

    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")