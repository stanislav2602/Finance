# Менеджер личных финансов

Пет-проект для учёта денег в рублях: доходы, расходы, категории, бюджет на месяц и графики.  
У каждого свой вход по email — данные не смешиваются (удобно, если пользуются двое).

## Запуск

Нужен [Docker](https://docs.docker.com/get-docker/).

```bash
git clone https://github.com/stanislav2602/Finance.git
cd Finance
docker compose up --build
```

Откройте в браузере: **http://127.0.0.1:8765/**

Остановить: `Ctrl+C`. Данные в базе сохраняются. Удалить базу полностью: `docker compose down -v`.

## С чего начать

1. **Регистрация** — email и пароль от 8 символов.
2. Добавляйте операции, настраивайте категории и бюджет.
3. В **«Данные»** можно скачать бэкап или загрузить CSV/JSON.

## Как выглядит
![Регистрация](docs/screenshots/registration.png)
![Вход](docs/screenshots/authorization.png)
![Обзор](docs/screenshots/review.png)
