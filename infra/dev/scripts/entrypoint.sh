#!/bin/sh
set -e

python manage.py migrate --noinput
python manage.py collectstatic --noinput
# dev-суперпользователь из DJANGO_SUPERUSER_* (если уже создан — пропускаем)
python manage.py createsuperuser --noinput 2>/dev/null || true

if [ "$DEBUG" = "True" ] || [ "$DEBUG" = "true" ]; then
    python manage.py runserver 0.0.0.0:"${BACKEND_PORT}"
else
    gunicorn voting.wsgi:application --bind 0.0.0.0:"${BACKEND_PORT}" --workers 3 --access-logfile -
fi
