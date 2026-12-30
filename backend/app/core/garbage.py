"""When Python looks for garbage.

It frees most things at once, when nobody refers to them any more. Only for things that
refer to each other it looks through the objects now and then, and while it does nobody
plays: about 2.4 microseconds for each object, 0.3 to 0.7 s for all those of a busy server,
every ten seconds. So:

- what the start made (code, models, routes) stays for ever, and is never looked at again;
- it looks at the new objects often, a few milliseconds each time;
- it looks at all of them only every few minutes.
"""

import gc

from app.core import metrics

# New objects before it looks at them; so many times before it looks at those that stayed;
# and so many of these before it looks at all.
_THRESHOLDS = (2_000, 50, 100)


def look_rarely() -> None:
    """Call it at the end of the start, once in each process."""
    gc.collect()
    gc.freeze()
    gc.set_threshold(*_THRESHOLDS)
    if metrics.garbage_pause not in gc.callbacks:
        gc.callbacks.append(metrics.garbage_pause)
