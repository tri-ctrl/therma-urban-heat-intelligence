FROM python:3.12-slim@sha256:cb33f7f771ecec2ef1225cf39b159591a040391bd73e4c01f00fdfc4c47611d2 AS build
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY services/science-worker/requirements.txt /app/requirements.txt
COPY packages/runtime/requirements.txt /app/runtime-requirements.txt
COPY packages/runtime/constraints.txt /app/constraints.txt
COPY packages/acquisition/requirements.txt /app/acquisition-requirements.txt
RUN --mount=type=secret,id=build_ca if test -s /run/secrets/build_ca; then cat /etc/ssl/certs/ca-certificates.crt /run/secrets/build_ca > /tmp/build-ca-bundle.pem; export PIP_CERT=/tmp/build-ca-bundle.pem; fi; pip install --timeout 120 --retries 5 --no-cache-dir -c constraints.txt -r requirements.txt -r runtime-requirements.txt -r acquisition-requirements.txt && rm -f /tmp/build-ca-bundle.pem
RUN apt-get update && apt-get install -y --no-install-recommends libexpat1 osmium-tool osmctools && rm -rf /var/lib/apt/lists/*
COPY packages/science/tile_requirements.txt /app/tile_requirements.txt
RUN --mount=type=secret,id=build_ca if test -s /run/secrets/build_ca; then cat /etc/ssl/certs/ca-certificates.crt /run/secrets/build_ca > /tmp/build-ca-bundle.pem; export PIP_CERT=/tmp/build-ca-bundle.pem; fi; pip install --timeout 30 --retries 3 --no-cache-dir -c constraints.txt -r tile_requirements.txt && rm -f /tmp/build-ca-bundle.pem
COPY packages/runtime/therma_runtime.py packages/runtime/test_runtime.py /app/
COPY services/science-worker/*.py /app/
COPY packages/acquisition/*.py /app/
COPY packages/science/*.py /app/
FROM build AS test
RUN python -m pytest -q
FROM build AS runtime
RUN useradd --create-home --uid 10001 therma
USER therma
EXPOSE 8002
CMD ["python","-m","uvicorn","main:app","--host","0.0.0.0","--port","8002"]
