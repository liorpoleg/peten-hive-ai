FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    # Serving over the network is the only reason this image exists; a container that fell back to
    # stdio would sit there doing nothing while looking healthy.
    HIVE_MCP_TRANSPORT=http \
    HIVE_MCP_HOST=0.0.0.0 \
    HIVE_MCP_PORT=8000

WORKDIR /app

# Dependencies first, so source edits do not invalidate the dependency layer.
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .

# The server holds a Segel-clearance credential and is reachable over the network, so it does not
# also run as root. It writes nothing: all state lives in Hive.
RUN useradd --system --create-home --uid 10001 hivemcp
USER hivemcp

EXPOSE 8000

# /healthz is deliberately outside the token check, so this needs no credential.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=4).status == 200 else 1)"

CMD ["hive-ai-mcp"]
