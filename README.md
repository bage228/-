# NEXUS Club Control System

Дипломный проект: система управления и мониторинга деятельности компьютерного клуба. Реализованы роли, dashboard, ПК и зоны, бронирования с проверкой пересечений, игровые сессии, тарифы, баланс, финансы, клиенты, сотрудники, игры, журнал действий и CSV-отчёт.

## Технологии

- Python 3.11+ и Django 5.2
- PostgreSQL 14+ (управление через pgAdmin)
- HTML5, CSS3, JavaScript, Bootstrap 5
- Django Admin и отдельный игровой dashboard

## Запуск с PostgreSQL

1. Установите Python и PostgreSQL с pgAdmin.
2. В pgAdmin создайте базу `cyberclub`: Servers → PostgreSQL → Databases → Create → Database.
3. В каталоге проекта выполните:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Переменные автоматически читаются из среды. В PowerShell перед запуском можно задать их так:

```powershell
$env:DB_NAME="cyberclub"
$env:DB_USER="postgres"
$env:DB_PASSWORD="123"
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Откройте `http://127.0.0.1:8000/`. Django Admin: `http://127.0.0.1:8000/admin/`.

## Демонстрационные аккаунты

| Роль | Логин | Пароль |
|---|---|---|
| Администратор | `admin` | `admin123` |
| Сотрудник | `operator` | `operator123` |
| Клиент | `client1` | `client123` |

## Быстрый запуск без PostgreSQL

Для презентации интерфейса без установленного сервера БД:

```powershell
$env:USE_SQLITE="True"
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

## Проверка

```powershell
python manage.py check
python manage.py test
```

## Структура

- `cyberclub/` — настройки и маршрутизация проекта;
- `club/models.py` — предметная модель;
- `club/views.py` — бизнес-сценарии и разграничение доступа;
- `club/forms.py` — формы с серверной валидацией;
- `club/admin.py` — Django Admin;
- `club/migrations/` — миграции БД;
- `club/management/commands/seed_demo.py` — демоданные;
- `templates/` и `static/` — адаптивный интерфейс.

> Пароль `123` оставлен только по условию дипломной работы. Для реального развёртывания задайте сложный пароль и отключите `DEBUG`.
