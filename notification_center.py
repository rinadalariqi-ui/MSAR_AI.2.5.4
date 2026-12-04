"""Session-scoped, deduplicated in-app notifications for MASAR."""
from __future__ import annotations

from datetime import datetime

MAX_NOTIFICATIONS = 40
MAX_EVENT_KEYS = 250


def add_notification(
    notifications,
    event_keys,
    *,
    event_key,
    title_ar,
    body_ar,
    title_en,
    body_en,
    icon="✨",
    created_at=None,
):
    """Add one notification only once per event key.

    Returns ``(notifications, event_keys, created)``. Oldest notifications
    are trimmed so the active browser session and backups remain compact.
    """
    current = list(notifications or [])
    keys = list(event_keys or [])
    key = str(event_key or "").strip()
    if not key or key in keys:
        return current[-MAX_NOTIFICATIONS:], keys[-MAX_EVENT_KEYS:], False

    item = {
        "event_key": key[:220],
        "title_ar": str(title_ar or "")[:140],
        "body_ar": str(body_ar or "")[:600],
        "title_en": str(title_en or "")[:140],
        "body_en": str(body_en or "")[:600],
        "icon": str(icon or "✨")[:12],
        "created_at": str(created_at or datetime.now().isoformat(timespec="seconds"))[:40],
        "read": False,
    }
    current.append(item)
    keys.append(key)
    return current[-MAX_NOTIFICATIONS:], keys[-MAX_EVENT_KEYS:], True


def mark_all_read(notifications):
    """Return a copy of notifications with every item marked as read."""
    return [{**item, "read": True} for item in (notifications or []) if isinstance(item, dict)]


def unread_count(notifications):
    return sum(1 for item in (notifications or []) if isinstance(item, dict) and not item.get("read", False))


def sanitize_notifications(raw_notifications, raw_event_keys=None):
    """Sanitize notification history restored from a user-created backup."""
    safe = []
    for item in (raw_notifications if isinstance(raw_notifications, list) else [])[-MAX_NOTIFICATIONS:]:
        if not isinstance(item, dict):
            continue
        event_key = item.get("event_key")
        title_ar, body_ar = item.get("title_ar"), item.get("body_ar")
        title_en, body_en = item.get("title_en"), item.get("body_en")
        created_at = item.get("created_at", "")
        icon = item.get("icon", "✨")
        if not all(isinstance(value, str) for value in (event_key, title_ar, body_ar, title_en, body_en, created_at, icon)):
            continue
        if not event_key or len(event_key) > 220 or len(title_ar) > 140 or len(title_en) > 140:
            continue
        if len(body_ar) > 600 or len(body_en) > 600 or len(created_at) > 40 or len(icon) > 12:
            continue
        read = item.get("read", False)
        if not isinstance(read, bool):
            continue
        safe.append({
            "event_key": event_key,
            "title_ar": title_ar,
            "body_ar": body_ar,
            "title_en": title_en,
            "body_en": body_en,
            "icon": icon,
            "created_at": created_at,
            "read": read,
        })

    keys = []
    if isinstance(raw_event_keys, list):
        keys = list(dict.fromkeys(
            value[:220] for value in raw_event_keys
            if isinstance(value, str) and value.strip() and len(value) <= 220
        ))[-MAX_EVENT_KEYS:]
    # Also retain keys represented in the visible history.
    keys = list(dict.fromkeys(keys + [item["event_key"] for item in safe]))[-MAX_EVENT_KEYS:]
    return safe, keys
