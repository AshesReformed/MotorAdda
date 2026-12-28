.PHONY: test up down logs

test:
	pytest -q
up:
	docker compose up --build -d
down:
	docker compose down
logs:
	docker compose logs -f --tail=100
