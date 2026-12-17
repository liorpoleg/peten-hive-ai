"""Shared OpenTelemetry tracer for manual spans.

Usage:
    from core.api.tracing import tracer

    with tracer.start_as_current_span("operation_name"):
        ...

When OTEL is not configured (OTEL_TRACES_EXPORTER=none), the tracer is a no-op —
span creation calls do nothing and have zero overhead.
"""

from opentelemetry import trace

tracer = trace.get_tracer("hive")
