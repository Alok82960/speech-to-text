# Speech to Text — production Dockerfile
FROM python:3.11-slim

# System deps: ffmpeg for audio/video decoding
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps first for layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy app source
COPY . .

# Pre-create transcripts dir
RUN mkdir -p /app/transcripts

ENV PORT=7860
EXPOSE 7860

# Run the app
CMD ["python", "app.py"]
