FROM python:3.12-slim@sha256:cb33f7f771ecec2ef1225cf39b159591a040391bd73e4c01f00fdfc4c47611d2
WORKDIR /app
COPY packages/runtime/requirements.txt /app/requirements.txt
COPY packages/runtime/constraints.txt /app/constraints.txt
RUN --mount=type=secret,id=build_ca if test -s /run/secrets/build_ca; then cat /etc/ssl/certs/ca-certificates.crt /run/secrets/build_ca > /tmp/build-ca-bundle.pem; export PIP_CERT=/tmp/build-ca-bundle.pem; fi; pip install --timeout 120 --retries 5 --no-cache-dir -c constraints.txt -r requirements.txt httpx==0.28.1 fastapi==0.115.12 jsonschema==4.25.1 && rm -f /tmp/build-ca-bundle.pem
RUN --mount=type=secret,id=build_ca if test -s /run/secrets/build_ca; then cat /etc/ssl/certs/ca-certificates.crt /run/secrets/build_ca > /tmp/build-ca-bundle.pem; export PIP_CERT=/tmp/build-ca-bundle.pem; fi; pip install --timeout 30 --retries 3 --no-cache-dir mapbox-vector-tile==2.2.0 Pillow==12.0.0 shapely==2.1.2 && rm -f /tmp/build-ca-bundle.pem
COPY packages/runtime/therma_runtime.py /app/
COPY tests/integration/check_stack.py tests/integration/check_workspace.py tests/integration/check_catalogue.py tests/integration/check_jobs.py /app/
COPY tests/integration/check_database.py tests/integration/check_acquisition.py tests/integration/check_lst.py /app/
COPY tests/integration/check_tiles.py /app/
COPY tests/integration/check_vegetation.py /app/
COPY tests/integration/check_hotspots.py tests/integration/check_urban_objects.py tests/integration/check_spatial_context.py /app/
COPY tests/integration/check_heat_profile.py /app/
COPY tests/integration/check_heat_diagnosis.py /app/
COPY tests/integration/check_exposure.py /app/
COPY tests/integration/check_recommendations.py /app/
COPY tests/integration/check_scenarios.py /app/
COPY tests/integration/check_validation.py /app/
COPY tests/integration/benchmark_quality.py tests/integration/check_gis.py /app/
COPY tests/integration/check_gis_layers.py /app/
COPY tests/integration/check_gis_exports.py /app/
COPY tests/integration/check_gis_scaffold.py /app/
COPY packages/contracts/openapi.json /app/openapi.json
COPY tests/fixtures/uploads /app/fixtures
RUN useradd --create-home --uid 10001 therma
USER therma
ENTRYPOINT ["python", "check_stack.py"]
