FROM node:24-bookworm-slim AS ui
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app/backend
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY backend/requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt && useradd -m iron
COPY backend/ ./
COPY --from=ui /app/frontend/dist /app/frontend/dist
USER iron
EXPOSE 8000
CMD ["sh","-c","python -m alembic upgrade head && exec python -m uvicorn app.main:app --no-access-log --host 0.0.0.0 --port ${PORT:-8000}"]
