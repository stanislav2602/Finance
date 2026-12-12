from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = f"sqlite:///{BACKEND_DIR / 'finance.db'}"
    frontend_dir: Path = PROJECT_ROOT / "frontend"
    secret_key: str = "dev-secret-change-in-env-min-32-characters-long"
    access_token_expire_minutes: int = 60 * 24 * 7
    jwt_algorithm: str = "HS256"


settings = Settings()