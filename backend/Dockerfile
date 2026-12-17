# API only, used by docker-compose. Build from the project root:
#   docker build -f backend/Dockerfile .
FROM python:3.12-slim
WORKDIR /app
# The MALLOC settings return memory after each photo check (peak drops from about 580 to 440 MB)
ENV MALLOC_TRIM_THRESHOLD_=100000 MALLOC_MMAP_THRESHOLD_=65536
ENV PYTHONUNBUFFERED=1
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app backend/app
COPY ai_engine ai_engine
COPY chatbot chatbot
COPY optimization optimization
COPY datasets datasets
WORKDIR /app/backend
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
