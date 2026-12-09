FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8002 \
    MODEL_PATH=/app/ml/recomendador_autolavado.joblib

WORKDIR /app

RUN pip install --no-cache-dir \
    "scikit-learn>=1.3.0" \
    "joblib>=1.3.0" \
    "pandas>=2.0.0" \
    "numpy>=1.24.0"

COPY autolavado_backend/ml/train_model.py /app/ml/train_model.py
COPY autolavado_backend/ml/recomendador_autolavado.joblib /app/ml/recomendador_autolavado.joblib
COPY autolavado_backend/lavados/reglas.py /app/reglas.py
COPY microservicios/ms_recomendador/app.py /app/app.py

EXPOSE 8002

CMD ["python", "app.py"]
