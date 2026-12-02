SERVICE ?= web
.PHONY: up down infra start test test-all logs ps smoke config
up:
	docker compose up -d --build --wait
infra:
	docker compose up -d --wait postgres redis seaweedfs
start:
	docker compose up -d --build --wait $(SERVICE)
test:
	docker compose build --no-cache $(SERVICE)-test
test-all:
	docker compose --profile test build --no-cache api-test web-test science-api-test science-worker-test tile-server-test
down:
	docker compose down
logs:
	docker compose logs -f $(SERVICE)
ps:
	docker compose ps
config:
	docker compose config --quiet
smoke:
	python3 scripts/smoke.py
