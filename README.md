# AskShket

Сайт вопросов и ответов для курса «Веб-технологии» в VK Технопарке.
Берман Михаил, группа 13.

- ДЗ1 — статическая вёрстка в `public/`.
- ДЗ2 — Django, шаблоны, маршруты и пагинация.
- ДЗ3 — PostgreSQL, модели, админка, вывод вопросов из базы и команда наполнения.
- ДЗ4 — вход, регистрация, профиль, публикация вопросов и ответов, голосование и выбор верного ответа.

- ДЗ5 — поиск по вопросам, кэш правой колонки, письма и обновление ответов в реальном времени.

## Docker Compose

Скопируйте `.env.example` в `.env.docker`. Заполните `DJANGO_SECRET_KEY` и
`POSTGRES_PASSWORD`. Для Centrifugo задайте два разных случайных значения в
`CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY` и `CENTRIFUGO_HTTP_API_KEY`.
Случайный ключ можно получить командой `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
Compose задаёт внутренние адреса PostgreSQL, Redis, SMTP и Centrifugo.

```bash
docker compose up --build -d
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py fill_db 10
```

Сайт — http://localhost:8000/, админка — http://localhost:8000/admin/.
Миграции и сборка статики выполняются при запуске. База и аватары
хранятся в именованных томах. Nginx отдаёт статику, загруженные аватары
и проксирует WebSocket. Письма в режиме разработки видны в MailDev
по адресу http://localhost:1080/. Redis хранит кэш, очередь и расписание
в разных логических базах. Celery Beat обновляет списки каждые 5 минут.

## Локальный запуск

Нужны Python 3.12+ и PostgreSQL. Создайте пустую базу и роль с доступом
к ней. Скопируйте `.env.example` в `.env.local` и укажите ключ Django
и параметры подключения к своей базе.

```bash
python -m venv .venv
```

Активируйте окружение (`./.venv/Scripts/Activate.ps1` в PowerShell,
`source .venv/bin/activate` в bash), затем выполните:

```bash
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Наполнение и проверка

```bash
python manage.py fill_db 10
python manage.py test
```

`fill_db` принимает целый коэффициент от 2. За запуск добавляет
`ratio` пользователей и тегов, `10 × ratio` вопросов,
`100 × ratio` ответов и `200 × ratio` оценок. Для объёма из задания
используйте `fill_db 10001`. Повторный запуск добавляет новый набор данных.
Для тестов роль PostgreSQL должна иметь право создавать тестовую базу.

Новые вопросы выводятся на `/`, лучшие — на `/hot/`, вопросы по тегу —
на `/tag/<тег>/`. Новые ответы идут первыми. После отправки ответа
откроется страница с этим ответом. За вопрос или ответ можно поставить
одну оценку и поменять её. Автор вопроса может отметить один верный ответ.

## Проверка ДЗ5

- Откройте вопрос в двух браузерных сессиях. Отправьте ответ из одной.
  В другой список на первой странице обновится, а на следующих появится уведомление.
- У автора вопроса с указанным email в MailDev появится письмо со ссылкой на ответ.
- Введите несколько букв в поиске шапки. Подсказки появятся после короткой паузы.
  Enter открывает страницу результатов. PostgreSQL ищет по заголовку и тексту.
- Для локального запуска вне Compose укажите адреса Redis, SMTP и Centrifugo
  в `.env.local`; для прямого подключения WebSocket задайте полный `CENTRIFUGO_WS_URL`.
  В двух отдельных терминалах запустите `celery -A application worker --pool=solo`
  и `celery -A application beat`.

Для просмотра ДЗ1 откройте `public/index.html`.
