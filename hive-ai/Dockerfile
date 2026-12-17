FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dependencies first, so source edits do not invalidate the dependency layer.
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .

# Durable state: the ledger lives here and is mounted as a named volume.
RUN mkdir -p /var/lib/hive-ai
VOLUME ["/var/lib/hive-ai"]

EXPOSE 8000
CMD ["hive-ai"]
