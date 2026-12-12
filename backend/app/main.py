from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.routers import analytics, auth, backup, budgets, categories, transactions

FRONTEND = settings.frontend_dir

app = FastAPI(
    title="Менеджер личных финансов",
    description="Учёт доходов и расходов в рублях, бюджет и аналитика. Мультипользовательский режим.",
    version="0.2.0",
)

app.include_router(auth.router, prefix="/api")
app.include_router(categories.router, prefix="/api")
app.include_router(transactions.router, prefix="/api")
app.include_router(budgets.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(backup.router, prefix="/api")


def _frontend_file(relative: str) -> Path:
    # Безопасный путь к файлу внутри каталога frontend
    root = FRONTEND.resolve()
    path = (FRONTEND / relative).resolve()
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Не найдено")
    try:
        path.relative_to(root)
    except ValueError as err:
        raise HTTPException(status_code=404, detail="Не найдено") from err
    return path


if FRONTEND.is_dir():
    app.mount("/css", StaticFiles(directory=FRONTEND / "css"), name="css")
    app.mount("/js", StaticFiles(directory=FRONTEND / "js"), name="js")
    pages_dir = FRONTEND / "pages"
    if pages_dir.is_dir():
        app.mount("/pages", StaticFiles(directory=pages_dir, html=True), name="pages")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    # Главная страница — дашборд
    return FileResponse(_frontend_file("index.html"))


@app.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    # Проверка живости сервиса
    return {"status": "ok"}