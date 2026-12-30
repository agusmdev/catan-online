"""A database pool that counts who waits for a connection."""

import time
from collections import Counter
from typing import Any

from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from sqlalchemy.pool import AsyncAdaptedQueuePool, ConnectionPoolEntry

from app.core.metrics import meters

# Of all pools of this process, for the alert in watch.py.
timeouts = 0
# How many operations wait now, by pool.
waiting: Counter[str] = Counter()


def counted_pool(name: str) -> type[AsyncAdaptedQueuePool]:
    """Return a pool class whose numbers have the label ``pool=<name>``."""
    waiting_now = meters.pool_waiting.labels(name)
    waited = meters.pool_wait.labels(name)
    gave_up = meters.pool_timeouts.labels(name)

    class CountedPool(AsyncAdaptedQueuePool):
        def __init__(self, *args: Any, **options: Any) -> None:
            super().__init__(*args, **options)
            # Also after ``dispose``, which makes a new pool of this class.
            meters.pool_size.labels(name).set(self.size())
            meters.pool_in_use.labels(name).set_function(self.checkedout)

        def _do_get(self) -> ConnectionPoolEntry:
            global timeouts
            if self.checkedout() < self.size():
                return super()._do_get()
            began = time.perf_counter()
            waiting[name] += 1
            waiting_now.inc()
            try:
                return super()._do_get()
            except PoolTimeoutError:
                timeouts += 1
                gave_up.inc()
                raise
            finally:
                waiting[name] -= 1
                waiting_now.dec()
                waited.observe(time.perf_counter() - began)

    return CountedPool
