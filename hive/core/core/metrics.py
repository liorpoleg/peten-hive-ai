"""Custom Prometheus metrics for Hive's performance-critical paths.

These track bulk operations and hot paths that ExportModelOperationsMixin misses
(bulk_create, QuerySet.update, QuerySet.delete bypass the model instance methods).

All metrics use the `hive_` prefix to avoid collision with django-prometheus's `django_` namespace.
"""

from prometheus_client import Histogram

# Queue.current_assignment() — bulk creates assignments for a user
QUEUE_ASSIGNMENT_DURATION = Histogram(
    "hive_queue_current_assignment_duration_seconds",
    "Time to compute Queue.current_assignment() including window function query, "
    "bulk_create for lectures/exercises, and post_save signal dispatch.",
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, float("inf")),
)

QUEUE_ASSIGNMENT_ITEMS = Histogram(
    "hive_queue_current_assignment_items_count",
    "Number of assignments created per current_assignment() call.",
    buckets=(0, 1, 2, 5, 10, 25, 50, float("inf")),
)

# QueueClosure.update_closures() — bulk creates/upserts closure records
CLOSURE_UPDATE_DURATION = Histogram(
    "hive_closure_update_duration_seconds",
    "Time to rebuild QueueClosure entries after queue item changes.",
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, float("inf")),
)

CLOSURE_UPDATE_ITEMS = Histogram(
    "hive_closure_update_items_count",
    "Number of QueueClosure records created per update_closures() call.",
    buckets=(0, 1, 5, 10, 25, 50, 100, 500, float("inf")),
)

# internal_update_current_assignment_task() — periodic recalculation
RECALC_DURATION = Histogram(
    "hive_assignment_recalc_duration_seconds",
    "Duration of the periodic assignment recalculation task. "
    "If this exceeds the beat interval, recalculations fall behind.",
    buckets=(0.1, 0.5, 1, 2, 5, 10, 30, 60, float("inf")),
)

RECALC_USERS = Histogram(
    "hive_assignment_recalc_users_count",
    "Number of users with valid=False processed per recalculation cycle.",
    buckets=(0, 1, 5, 10, 25, 50, 100, float("inf")),
)
