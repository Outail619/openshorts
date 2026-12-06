FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    curl \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    git \
    fontconfig \
    fonts-liberation \
    fonts-noto-core \
    fonts-noto-color-emoji \
    && rm -rf /var/lib/apt/lists/*

# Install Node.js 22
RUN curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
COPY requirements.txt requirements-billing.txt requirements-cpu.lock requirements-gpu.lock ./
RUN python -m venv /opt/venv && . /opt/venv/bin/activate \
    && pip install --no-cache-dir pip==26.3 \
    && if [ "$GPU" != "1" ]; then \
          pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu \
            torch==2.11.0 torchvision==0.26.0; \
        fi \
    && LOCK="requirements-cpu.lock" \
    && if [ "$GPU" = "1" ]; then LOCK="requirements-gpu.lock"; fi \
    && pip install --no-cache-dir -r "$LOCK" \
    && pip install --no-index --no-deps -q -r requirements.txt -r requirements-billing.txt

# Copy source code
COPY . .

# Default command
ENV PATH="/opt/venv/bin:$PATH"
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]