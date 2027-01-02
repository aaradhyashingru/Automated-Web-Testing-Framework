# Multi-stage Dockerfile for OrangeHRM Test Framework
# Builder stage
FROM python:3.12-slim AS builder

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy and install dependencies with hashes
COPY requirements.lock requirements-dev.lock ./
RUN pip install --no-cache-dir --require-hashes -r requirements-dev.lock

# Runtime stage
FROM python:3.12-slim AS runtime

# Install runtime dependencies including Chrome
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget \
    gnupg \
    unzip \
    fonts-liberation \
    libappindicator3-1 \
    libasound2 \
    libatk-bridge2.0-0 \
    libatk1.0-0 \
    libatspi2.0-0 \
    libcups2 \
    libdbus-1-3 \
    libdrm2 \
    libgbm1 \
    libgtk-3-0 \
    libnspr4 \
    libnss3 \
    libwayland-client0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxkbcommon0 \
    libxrandr2 \
    libxss1 \
    libxtst6 \
    xdg-utils \
    && rm -rf /var/lib/apt/lists/*

# Install Chrome
RUN wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | apt-key add - \
    && echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" > /etc/apt/sources.list.d/google-chrome.list \
    && apt-get update && apt-get install -y --no-install-recommends google-chrome-stable \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r testuser && useradd -r -g testuser -m -d /home/testuser -s /bin/bash testuser

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Create working directory
WORKDIR /app

# Copy application code
COPY --chown=testuser:testuser . .

# Create directories for artifacts
RUN mkdir -p /app/reports /app/screenshots /app/logs /app/testdata \
    && chown -R testuser:testuser /app

# Switch to non-root user
USER testuser

# Set environment variables
ENV PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    CHROME_NO_SANDBOX=1 \
    HEADLESS=true

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python -c "import sys; sys.exit(0)"

# Default command
ENTRYPOINT ["python", "-m", "pytest"]
CMD ["-m", "smoke or regression", "--tb=short"]

# Metadata labels
LABEL org.opencontainers.image.title="OrangeHRM Test Framework" \
      org.opencontainers.image.description="Selenium + PyTest framework for OrangeHRM testing" \
      org.opencontainers.image.version="2.1.0" \
      org.opencontainers.image.authors="Aaradhya Shingru" \
      org.opencontainers.image.source="https://github.com/your-org/orangehrm-test-framework" \
      org.opencontainers.image.documentation="https://github.com/your-org/orangehrm-test-framework/blob/main/README.md" \
      org.opencontainers.image.licenses="MIT"