FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SQLITE_DB_PATH=/app/data/db.sqlite3

WORKDIR /app

COPY autolavado_backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY autolavado_backend /app
RUN mkdir -p /app/data

EXPOSE 8001

CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py seed_catalogo && python manage.py runserver 0.0.0.0:8001"]
