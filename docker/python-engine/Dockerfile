# Multi-stage build for Python engine
FROM python:3.11-alpine AS builder

# Install build dependencies
RUN apk add --no-cache \
    gcc \
    g++ \
    musl-dev \
    libffi-dev \
    openssl-dev \
    postgresql-dev \
    && rm -rf /var/cache/apk/*

# Install Poetry
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir poetry==1.7.1

# Set working directory
WORKDIR /app

# Copy Poetry files
# Keep lockfile optional to avoid build failure when poetry.lock is absent.
COPY python-engine/pyproject.toml ./

# Configure Poetry: Don't create virtual env, install to system
RUN poetry config virtualenvs.create false && \
    poetry config cache-dir /tmp/poetry-cache

# Install dependencies (only production dependencies)
RUN poetry install --no-interaction --no-ansi --no-root --only=main && \
    rm -rf /tmp/poetry-cache

# Production stage
FROM python:3.11-alpine

# Install runtime dependencies only
RUN apk add --no-cache \
    libffi \
    openssl \
    && rm -rf /var/cache/apk/*

# Set working directory
WORKDIR /app

# Create non-root user
RUN addgroup -S appuser && adduser -S appuser -G appuser

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY --chown=appuser:appuser python-engine/src /app/src
COPY --chown=appuser:appuser python-engine/scripts /app/scripts

# Create data directory with proper permissions
RUN mkdir -p /app/data/parquet /app/data/duckdb && \
    chown -R appuser:appuser /app/data

# Set environment variables
ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=5).read()" || exit 1

# Run the application
CMD ["uvicorn", "alphapulse.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
