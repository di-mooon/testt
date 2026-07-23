up:
	docker compose up -d --build

down:
	docker compose down

restart:
	docker compose down && docker compose up -d --build --remove-orphans

# рестарт кода без пересборки; nginx перезапускается обязательно,
# иначе он держит закешированный IP старого backend-контейнера (502)
restart-app:
	docker compose restart backend celery-worker nginx

logs:
	docker compose logs -f backend celery-worker

ps:
	docker compose ps

test:
	docker compose exec backend pytest

makemigrations:
	docker compose exec backend python manage.py makemigrations

migrate:
	docker compose exec backend python manage.py migrate

createsuperuser:
	docker compose exec backend python manage.py createsuperuser

shell:
	docker compose exec backend python manage.py shell
