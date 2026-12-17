# The whole project as one service: the API, live notifications, AI models and the website.
FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
# The MALLOC settings return memory after each photo check (peak drops from about 580 to 440 MB)
ENV MALLOC_TRIM_THRESHOLD_=100000 MALLOC_MMAP_THRESHOLD_=65536
ENV PYTHONUNBUFFERED=1 ENVIRONMENT=production PORT=8000
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app backend/app
COPY ai_engine ai_engine
COPY chatbot chatbot
COPY optimization optimization
COPY datasets datasets
COPY --from=web /web/dist frontend/dist
WORKDIR /app/backend
EXPOSE 8000
# One worker: live notifications are kept in this process's memory
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
