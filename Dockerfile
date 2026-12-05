FROM python:3.11-slim

# Install system dependencies (FFmpeg + CA certificates for secure RTMP/HTTPS)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy dependency definition
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . .

# Ensure upload/log directories exist with permissions
RUN mkdir -p /app/uploads /app/logs && chmod -R 777 /app/uploads /app/logs

# Expose port (7860 is default for Hugging Face Spaces & Render/Docker)
EXPOSE 7860

# Run FastAPI app
CMD ["uvicorn", "app:APP", "--host", "0.0.0.0", "--port", "7860"]
