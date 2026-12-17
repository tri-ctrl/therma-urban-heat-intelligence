FROM python:3.12-slim@sha256:cb33f7f771ecec2ef1225cf39b159591a040391bd73e4c01f00fdfc4c47611d2 AS build
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgdal-dev g++ && rm -rf /var/lib/apt/lists/*
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY services/science-api/requirements.txt /app/requirements.txt
COPY services/science-api/catalog_requirements.txt /app/catalog_requirements.txt
COPY packages/runtime/requirements.txt /app/runtime-requirements.txt
COPY packages/runtime/constraints.txt /app/constraints.txt
RUN --mount=type=secret,id=build_ca if test -s /run/secrets/build_ca; then cat /etc/ssl/certs/ca-certificates.crt /run/secrets/build_ca > /tmp/build-ca-bundle.pem; export PIP_CERT=/tmp/build-ca-bundle.pem; fi; pip install --timeout 120 --retries 5 --no-cache-dir -c constraints.txt -r requirements.txt -r runtime-requirements.txt -r catalog_requirements.txt && rm -f /tmp/build-ca-bundle.pem
COPY packages/science/tile_requirements.txt /app/tile_requirements.txt
RUN --mount=type=secret,id=build_ca if test -s /run/secrets/build_ca; then cat /etc/ssl/certs/ca-certificates.crt /run/secrets/build_ca > /tmp/build-ca-bundle.pem; export PIP_CERT=/tmp/build-ca-bundle.pem; fi; pip install --timeout 30 --retries 3 --no-cache-dir -c constraints.txt -r tile_requirements.txt && rm -f /tmp/build-ca-bundle.pem
COPY packages/runtime/therma_runtime.py packages/runtime/test_runtime.py /app/
COPY services/science-api/*.py /app/
COPY packages/science/tile_verification.py /app/
COPY packages/acquisition/acquisition.py /app/
COPY packages/science/vegetation.py packages/science/landcover.py packages/science/vegetation_job.py packages/science/vegetation_verification.py packages/science/cog.py /app/
COPY packages/science/hotspots.py packages/science/hotspot_job.py packages/science/urban_objects.py /app/
COPY services/science-api/solar_requirements.txt /app/solar_requirements.txt
RUN --mount=type=secret,id=build_ca if test -s /run/secrets/build_ca; then cat /etc/ssl/certs/ca-certificates.crt /run/secrets/build_ca > /tmp/build-ca-bundle.pem; export PIP_CERT=/tmp/build-ca-bundle.pem; fi; pip install --timeout 30 --retries 3 --no-cache-dir -c constraints.txt -r solar_requirements.txt && rm -f /tmp/build-ca-bundle.pem
COPY packages/science/solar.py packages/science/test_solar.py packages/science/building_shadows.py packages/science/test_building_shadows.py /app/
COPY packages/science/pedestrian_shading.py packages/science/test_pedestrian_shading.py /app/
COPY packages/science/intervention_shadows.py /app/
FROM build AS test
RUN python -m pytest -q
FROM build AS runtime
RUN useradd --create-home --uid 10001 therma
USER therma
EXPOSE 8000
CMD ["python","-m","uvicorn","main:app","--host","0.0.0.0","--port","8000"]
