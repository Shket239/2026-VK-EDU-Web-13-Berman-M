# AskShket

Сайт вопросов и ответов для курса «Веб-технологии» в VK Технопарке.
Берман Михаил, группа 13.

- ДЗ1 — статическая вёрстка в `public/`.
- ДЗ2 — Django, шаблоны, маршруты и пагинация.
- ДЗ3 — PostgreSQL, модели, админка, вывод вопросов из базы и команда наполнения.
- ДЗ4 — вход, регистрация, профиль, публикация вопросов и ответов, голосование и выбор верного ответа.

## Docker Compose

Скопируйте `.env.example` в `.env.docker`. Заполните `DJANGO_SECRET_KEY` и
`POSTGRES_PASSWORD`. Compose сам задаёт адрес базы для контейнера Django.

```bash
docker compose up --build -d
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py fill_db 10
```

Сайт — http://localhost:8000/, админка — http://localhost:8000/admin/.
Миграции и сборка статики выполняются при запуске. База и аватары
хранятся в именованных томах. Nginx отдаёт статику и загруженные аватары.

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
на `/tag/<тег>/`. Ответы идут в порядке добавления. После отправки ответа
откроется страница с этим ответом. За вопрос или ответ можно поставить
одну оценку и поменять её. Автор вопроса может отметить один верный ответ.

Для просмотра ДЗ1 откройте `public/index.html`.
