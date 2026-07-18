# Use official lightweight Python image
FROM python:3.10-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    # Set HF and cache directories inside /app/cache to allow mounting/caching
    HF_HOME=/app/cache/huggingface \
    XDG_CACHE_HOME=/app/cache

# Set work directory
WORKDIR /app

# Install system dependencies
# ffmpeg is required for video/audio processing.
# git and build-essential are required for building/installing some python wheels.
# libsndfile1 is required by librosa.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    git \
    build-essential \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements.txt first to exploit Docker layer caching
COPY requirements.txt .

# Force setuptools<81 across ALL pip build environments (including isolated build envs)
# This fixes openai-whisper's legacy setup.py needing pkg_resources
RUN echo "setuptools<81" > /tmp/constraints.txt
ENV PIP_CONSTRAINT=/tmp/constraints.txt

RUN pip install --upgrade pip "setuptools<81" wheel

# Install dependencies from requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Pre-install dynamically imported/installed python packages in step nodes
# to prevent download overhead and lag at runtime.
RUN pip install --no-cache-dir \
    faster-whisper \
    librosa \
    sarvamai \
    pyannote.audio \
    huggingface-hub \
    edge-tts \
    pydub \
    requests \
    uvicorn \
    fastapi \
    python-dotenv \
    langgraph

# Copy project files
COPY . .

# Ensure standard working directories exist
RUN mkdir -p inputs outputs static temp /app/cache

# Expose the API port
EXPOSE 8000

# Start FastAPI application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]