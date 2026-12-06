FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app backend/app
COPY scripts/local_emulators.py scripts/dataset_common.py scripts/
COPY datasets/knowledge datasets/knowledge
USER 65534:65534
EXPOSE 8080
CMD ["python", "-m", "backend.app"]
