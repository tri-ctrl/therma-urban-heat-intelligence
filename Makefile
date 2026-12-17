SERVICE ?= web
BUNDLE ?= .artifacts/release/therma-LOCAL-RESEARCH-ONLY.tar.gz
GIS_BUNDLE ?= .artifacts/release/therma-3.0.0-gis-LOCAL-RESEARCH-ONLY.tar.gz
.PHONY: up down infra database start test test-all logs ps smoke config check integration research-package verify-research-package gis-research-package verify-gis-research-package
up:
	docker compose up -d --build --wait
infra:
	docker compose up -d --build --wait postgres database-init redis seaweedfs storage-init
database:
	docker compose up -d --build --wait postgres database-init api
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
check:
	python3 scripts/check_status.py
	python3 -m unittest discover -s tests -v
	docker compose config --quiet
integration:
	python3 scripts/integration.py
research-package:
	python3 scripts/package_research.py --output "$(BUNDLE)"
verify-research-package:
	python3 scripts/package_research.py --verify "$(BUNDLE)"
gis-research-package:
	python3 scripts/package_research.py --output "$(GIS_BUNDLE)"
verify-gis-research-package:
	python3 scripts/package_research.py --verify "$(GIS_BUNDLE)"
