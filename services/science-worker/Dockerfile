FROM python:3.12-slim AS build
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py test_main.py ./
FROM build AS test
RUN python -m pytest -q
FROM build AS runtime
RUN useradd --create-home --uid 10001 therma
USER therma
EXPOSE 8002
CMD ["python","-m","uvicorn","main:app","--host","0.0.0.0","--port","8002"]
