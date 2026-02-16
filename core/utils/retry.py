import time
import logging
from functools import wraps

logger = logging.getLogger(__name__)


def retry(max_attempts=3, delay=1, backoff=2, exceptions=(Exception,)):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            attempt = 0
            while attempt < max_attempts:
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    attempt += 1
                    if attempt == max_attempts:
                        logger.error(f"{func.__name__} failed after {max_attempts} attempts: {e}")
                        raise
                    sleep_time = delay * (backoff ** (attempt - 1))
                    logger.warning(f"{func.__name__} failed (attempt {attempt}): {e}. Retrying in {sleep_time}s")
                    time.sleep(sleep_time)
            return None

        return wrapper

    return decorator
