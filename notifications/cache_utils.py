import logging

from django.core.cache import cache

logger = logging.getLogger("interntrack.cache")


def student_cache_key(user_id):
    return f"dashboard:student:{user_id}"


ADMIN_CACHE_KEY = "dashboard:admin"


def safe_cache_get(key):
    try:
        return cache.get(key)
    except Exception:
        logger.warning("Cache read failed for %s", key, exc_info=True)
        return None


def safe_cache_set(key, value, timeout):
    try:
        cache.set(key, value, timeout)
    except Exception:
        logger.warning("Cache write failed for %s", key, exc_info=True)


def invalidate_user_dashboard(user_id):
    if not user_id:
        return
    try:
        cache.delete(student_cache_key(user_id))
    except Exception:
        logger.warning("Cache delete failed for user %s", user_id, exc_info=True)


def invalidate_admin_dashboard():
    try:
        cache.delete(ADMIN_CACHE_KEY)
    except Exception:
        logger.warning("Admin cache delete failed", exc_info=True)


def invalidate_for_user(user_id):
    invalidate_user_dashboard(user_id)
    invalidate_admin_dashboard()
