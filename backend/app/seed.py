from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.category import Category, CategoryKind

DEFAULT_CATEGORIES: list[tuple[str, CategoryKind, str]] = [
    ("Зарплата", CategoryKind.income, "#22c55e"),
    ("Прочий доход", CategoryKind.income, "#14b8a6"),
    ("Еда", CategoryKind.expense, "#f97316"),
    ("Транспорт", CategoryKind.expense, "#3b82f6"),
    ("Жильё", CategoryKind.expense, "#8b5cf6"),
    ("Подписки", CategoryKind.expense, "#ec4899"),
    ("Развлечения", CategoryKind.expense, "#eab308"),
    ("Здоровье", CategoryKind.expense, "#ef4444"),
    ("Прочее", CategoryKind.expense, "#64748b"),
]


def seed_categories_for_user(db: Session, user_id: int) -> None:
    # Начальные категории для нового пользователя
    existing = db.scalar(select(Category.id).where(Category.user_id == user_id).limit(1))
    if existing is not None:
        return
    for name, kind, color in DEFAULT_CATEGORIES:
        db.add(Category(user_id=user_id, name=name, kind=kind, color=color))
    db.flush()