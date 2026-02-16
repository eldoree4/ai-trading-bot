import time
import logging
from functools import wraps

logger = logging.getLogger(__name__)


def circuit_breaker(failure_threshold=5, reset_timeout=60):
    def decorator(func):
        failures = 0
        last_failure_time = 0
        circuit_open = False

        @wraps(func)
        def wrapper(*args, **kwargs):
            nonlocal failures, last_failure_time, circuit_open

            if circuit_open:
                if time.time() - last_failure_time > reset_timeout:
                    logger.info(f"Circuit breaker reset for {func.__name__}")
                    circuit_open = False
                    failures = 0
                else:
                    raise Exception(f"Circuit breaker open for {func.__name__}")

            try:
                result = func(*args, **kwargs)
                failures = 0
                return result
            except Exception as e:
                failures += 1
                last_failure_time = time.time()
                if failures >= failure_threshold:
                    circuit_open = True
                    logger.error(f"Circuit breaker triggered for {func.__name__} after {failures} failures")
                raise

        return wrapper

    return decorator
