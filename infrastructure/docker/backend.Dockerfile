FROM python:3.12-slim AS source
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/*
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app
WORKDIR /app
ARG APP_UID=1000
ARG APP_GID=1000
RUN groupadd --gid $APP_GID whale && useradd --uid $APP_UID --gid whale --home /app whale
COPY infrastructure/requirements /requirements
COPY apps/api apps/api
COPY apps/worker apps/worker
COPY backend backend
COPY backtester backtester
COPY core core
COPY shared shared
COPY integrations/paper integrations/paper
COPY integrations/delta integrations/delta
COPY integrations/mt5/client integrations/mt5/client
COPY mql5_scripts mql5_scripts
COPY pinescripts pinescripts
COPY strategies strategies
COPY research/backtesting research/backtesting
COPY research/optimization research/optimization
RUN mkdir -p /app/reports /app/data /app/models && chown -R whale:whale /app

FROM source AS api
RUN pip install --no-cache-dir -r /requirements/api.txt
USER whale
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "apps.api.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]

FROM source AS worker
RUN pip install --no-cache-dir -r /requirements/worker.txt
USER whale
CMD ["python", "-m", "apps.worker.main"]

FROM source AS research
ARG INCLUDE_ML=false
RUN if [ "$INCLUDE_ML" = "true" ]; then pip install --no-cache-dir -r /requirements/ml.txt; else pip install --no-cache-dir -r /requirements/research.txt; fi
USER whale
CMD ["python", "-m", "apps.worker.research.main"]
