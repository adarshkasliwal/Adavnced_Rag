FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    tesseract-ocr \
    libglib2.0-0 \
    libsm6 \
    libxrender1 \
    libxext6 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy the same requirements as backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download spaCy model
RUN python -m spacy download en_core_web_sm

# Copy backend context since Celery imports from it
COPY backend/ .

# Copy worker specific code
COPY worker/celery_worker.py .

CMD ["celery", "-A", "celery_worker", "worker", "--loglevel=info", "--pool=threads", "--concurrency=4"]
