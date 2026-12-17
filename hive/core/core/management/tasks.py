import logging
import time

from celery import shared_task

from core.api.lock import LOCK_EXPIRE, lock
from core.management.models import CourseUser, UserHistory
from core.metrics import RECALC_DURATION, RECALC_USERS

logger = logging.getLogger(__name__)


@shared_task(
    soft_time_limit=LOCK_EXPIRE - 60,
    time_limit=LOCK_EXPIRE - 10,
)  # 4 minutes soft limit, 5 minutes minus 10 seconds hard limit, to make sure we release the lock cleanly
def update_current_assignment_task() -> None:
    with lock("current_assignment_task_lock") as acquired:
        if not acquired:
            logger.warning("Assignment recalculation is locked, skipping")
            return
        internal_update_current_assignment_task()


def internal_update_current_assignment_task() -> None:
    start = time.monotonic()

    users = (
        CourseUser.objects.filter(valid=False)
        .select_related("queue", "user_queue")
        .prefetch_related("current_assignment_options")
    )
    histories = []
    if users:
        logger.info(f"Recalculating current assignments for users {[user.number for user in users]}")
    for user in users:
        user.update_current_assignment()
        histories.append(UserHistory.create_history(user))
    UserHistory.objects.bulk_create(histories)

    RECALC_DURATION.observe(time.monotonic() - start)
    RECALC_USERS.observe(len(histories))
