FROM hive/core-base

# Set workdir inside docker
WORKDIR /core

# Create local files and directories
RUN mkdir -p /mnt/static \
    && mkdir -p /tmp/profiling \
    && mkdir -p /tmp/prometheus_multiproc

# Enable prometheus multiprocess mode (required for gunicorn with multiple workers)
ENV PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus_multiproc

# Django settings module — must be an ENV because opentelemetry-instrument
# initialises Django instrumentation before wsgi.py/celery.py run.
ENV DJANGO_SETTINGS_MODULE=core.settings

# OpenTelemetry configuration
# OTEL_TRACES_EXPORTER defaults to "none" (no-op). Set to "otlp" via docker-compose to enable.
ENV OTEL_SERVICE_NAME=hive-core
ENV OTEL_TRACES_EXPORTER=none
ENV OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317
ENV OTEL_EXPORTER_OTLP_INSECURE=true
# Capture request/response details for richer traces
ENV OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SERVER_REQUEST="content-type,accept"
ENV OTEL_PYTHON_DJANGO_INSTRUMENT="true"
# Enable SQL commenter — adds trace context as SQL comments so pg_stat_statements can correlate with traces
ENV OTEL_PYTHON_PSYCOPG2_ENABLE_COMMENTER="true"

# Copy our code
COPY . .

# Run the server
CMD ["supervisord", "-c", "supervisord.conf"]
