FROM python:3.11-slim-bookworm

LABEL maintainer="itzluthfi"
LABEL description="PetaniProxy - High-Performance Rotating Proxy Gateway, WARP & Scraper Suite"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8888 \
    GATEWAY_HOST=0.0.0.0

WORKDIR /app

# System utilities for networking/healthcheck + unprivileged runtime user
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

# Install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY --chown=app:app . .
# Runtime uid (compose PUID/PGID) may differ from the image user; keep sources readable.
RUN chmod -R a+rX /app && mkdir -p /app/output && chown app:app /app/output

# Expose gateway port
EXPOSE 8888

# Healthcheck: first harvest can take minutes on free feeds, so allow a long start period.
HEALTHCHECK --interval=30s --timeout=5s --start-period=180s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8888/api/status || exit 1

# Run unprivileged; docker-compose can override with PUID/PGID for bind mounts.
USER app

# Default command: run 24/7 rotating proxy gateway (validated by tests/test_docker_cli.py)
CMD ["python", "main.py", "--daemon-gateway"]
