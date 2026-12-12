from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    # Хеш пароля для хранения в БД
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    # Проверка пароля при входе
    return pwd_context.verify(plain, hashed)


def create_access_token(user_id: int) -> str:
    # JWT с id пользователя
    expire = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_user_id(token: str) -> int | None:
    # Извлечение id из JWT или None при ошибке
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        sub = payload.get("sub")
        if sub is None:
            return None
        return int(sub)
    except (JWTError, ValueError):
        return None