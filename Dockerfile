# Production Dockerfile: builds frontend static files + Python backend
# Frontend build stage
FROM node:20-slim AS frontend-build
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

# Backend stage
FROM python:3.13-slim
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api/ api/
COPY database/ database/
COPY llm/ llm/
COPY models/ models/
COPY services/ services/
COPY alembic/ alembic/
COPY alembic.ini .

# Copy built frontend static files
COPY --from=frontend-build /app/frontend/dist /app/static

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn api.main:app --host 0.0.0.0 --port 8000"]
