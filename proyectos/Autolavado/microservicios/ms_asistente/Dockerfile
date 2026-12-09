FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8003 \
    MODEL_PATH=/app/ml/modelo_asistente.joblib

WORKDIR /app

RUN pip install --no-cache-dir \
    "scikit-learn>=1.3.0" \
    "joblib>=1.3.0" \
    "numpy>=1.24.0" \
    "requests>=2.31.0"

COPY autolavado_backend/ml/train_assistant.py /app/ml/train_assistant.py
COPY autolavado_backend/ml/modelo_asistente.joblib /app/ml/modelo_asistente.joblib
COPY microservicios/ms_asistente/app.py /app/app.py

EXPOSE 8003

CMD ["python", "app.py"]
