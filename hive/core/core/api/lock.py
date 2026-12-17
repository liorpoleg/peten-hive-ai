import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager

from django.core.cache import cache

logger = logging.getLogger(__name__)

LOCK_EXPIRE = 5 * 60  # 5 minutes


@contextmanager
def lock(lock_name: str) -> Iterator[bool]:
    timeout_at = time.monotonic() + LOCK_EXPIRE - 3  # 3 seconds buffer to be safe
    acquired = cache.add(lock_name, "1", timeout=LOCK_EXPIRE)
    try:
        yield acquired
    finally:
        if acquired:
            now = time.monotonic()
            if now < timeout_at:
                cache.delete(lock_name)
            else:
                logger.warning(f"Held onto lock for too long it expired: {lock_name=}, {timeout_at=}, {now=}")
