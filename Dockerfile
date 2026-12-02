FROM node:22-bookworm-slim AS frontend-build

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./

RUN npm ci

COPY frontend/ ./

COPY results/evaluation/ /app/results/evaluation/

RUN npm run build

FROM python:3.14.10-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    PORT=10000

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    libgomp1 \
    libstdc++6 \
    ca-certificates \
    git && \
    rm -rf /var/lib/apt/lists/*

COPY requirements-runtime.txt .

RUN python -m pip install --upgrade pip && \
    python -m pip install -r requirements-runtime.txt && \
    python -m pip check

COPY . .

COPY --from=frontend-build /app/frontend/dist /app/frontend/dist

RUN useradd --create-home quantci && \
    chown -R quantci:quantci /app

USER quantci

EXPOSE 10000

CMD ["sh", "-c", "python -m alembic upgrade head && exec python -m uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1"]
