import logging
import traceback
from functools import wraps

logger = logging.getLogger(__name__)


def safe_execute(default=None, log_error=True):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if log_error:
                    logger.error(f"Safe execute failed in {func.__name__}: {e}\n{traceback.format_exc()}")
                return default

        return wrapper

    return decorator
