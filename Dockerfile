FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir \
  --prefix=/install -r requirements.txt

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENV NOTES_DB_PATH=/app/data/notes.db
RUN groupadd -r appuser \
  && useradd -r -g appuser appuser \
  && mkdir -p /app/data \
  && chown -R appuser:appuser /app
WORKDIR /app
COPY --from=builder /install /usr/local
COPY --chown=appuser:appuser app ./app
# USER appuser
EXPOSE 5000
HEALTHCHECK --interval=30s --timeout=3s \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:5000/health')"
CMD ["gunicorn","-b","0.0.0.0:5000","app.main:app"]
