# BESSAtlas Europe API — FastAPI 容器镜像（monorepo 根 context）
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY packages/report-generator /packages/report-generator
COPY database /database
COPY apps/api /app

RUN pip install -r requirements.txt \
    && pip install -r /database/requirements.txt

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
