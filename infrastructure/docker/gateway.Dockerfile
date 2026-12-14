FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY infrastructure/requirements/api.txt /requirements/api.txt
COPY infrastructure/requirements/gateway.txt /requirements/gateway.txt
RUN pip install --no-cache-dir -r /requirements/api.txt -r /requirements/gateway.txt

COPY backend/core backend/core
COPY backend/data_feeds backend/data_feeds
COPY backend/brokers/mt5/gateway backend/brokers/mt5/gateway
COPY backend/shared backend/shared

RUN useradd --create-home --uid 1000 gateway \
    && mkdir -p /var/lib/tradelikewhale \
    && chown -R gateway:gateway /app /var/lib/tradelikewhale

USER gateway
EXPOSE 8010

CMD ["python", "-m", "uvicorn", "backend.brokers.mt5.gateway.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8010"]
