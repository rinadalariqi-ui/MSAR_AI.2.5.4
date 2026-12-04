"""Safe, versioned JSON workspace export/import helpers."""
from __future__ import annotations

import json
import math

FORMAT = "masar-workspace"
VERSION = 1
MAX_BACKUP_BYTES = 1_000_000
PROFILE_FIELDS = {
    "full_name": 120,
    "target_country": 100,
    "degree_level": 40,
    "preferred_study_level": 40,
    "major": 160,
    "interests": 1200,
    "gpa_scale": 10,
    "gpa": 20,
    "english_level": 40,
    "english_test": 60,
    "english_score": 20,
}
ALLOWED_STATUSES = {
    "Not submitted", "In progress", "Submitted by me",
    "Accepted (confirmed)", "Not selected (confirmed)",
}


def build_workspace(*, profile, saved_ids, compare_ids, journey_done,
                    application_status, journey_scholarship_id, chat,
                    notifications=None, notification_event_keys=None):
    return {
        "format": FORMAT,
        "version": VERSION,
        "profile": profile,
        "saved_ids": saved_ids,
        "compare_ids": compare_ids,
        "journey_done": journey_done,
        "application_status": application_status,
        "journey_scholarship_id": journey_scholarship_id,
        "chat": chat,
        "notifications": notifications or [],
        "notification_event_keys": notification_event_keys or [],
    }


def _safe_profile(raw):
    if not isinstance(raw, dict):
        return None
    profile = {}
    for key, max_length in PROFILE_FIELDS.items():
        value = raw.get(key)
        if value is None:
            continue
        if key == "gpa":
            try:
                number = float(value)
            except (TypeError, ValueError):
                return None
            if not math.isfinite(number):
                return None
            profile[key] = number
        elif key == "english_score":
            try:
                number = float(value)
            except (TypeError, ValueError):
                return None
            if not math.isfinite(number) or number < 0:
                return None
            profile[key] = number
        elif isinstance(value, (str, int, float)):
            text = str(value).strip()
            if len(text) > max_length:
                return None
            profile[key] = text
        else:
            return None
    if profile.get("gpa") is not None:
        scale = str(profile.get("gpa_scale", "100") or "100")
        # Older workspace backups may contain a value recorded on 4.0/5.0.
        # Keep the rest of the student's workspace, but clear that one value
        # so it must be entered again on the new 100-point basis. Never relabel
        # an old GPA value as a percentage.
        if scale not in {"100", "100.0"}:
            profile["gpa"] = None
            profile["gpa_scale"] = "100"
            profile["gpa_needs_update"] = True
        elif not 0 <= profile["gpa"] <= 100:
            return None
    elif profile.get("gpa_scale") not in (None, "", "100", "100.0"):
        profile["gpa_scale"] = "100"
        profile["gpa_needs_update"] = True
    if profile.get("english_test") and profile.get("english_score") is not None:
        limits = {"IELTS": 9.0, "TOEFL": 120.0, "Duolingo English Test": 160.0}
        limit = limits.get(profile["english_test"])
        if limit is not None and profile["english_score"] > limit:
            return None
    return profile


def restore_workspace(raw_bytes, valid_ids):
    """Return a sanitized state dict or None; never deserialize executable objects."""
    if not isinstance(raw_bytes, (bytes, bytearray)) or len(raw_bytes) > MAX_BACKUP_BYTES:
        return None
    try:
        payload = json.loads(bytes(raw_bytes).decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
        return None
    if not isinstance(payload, dict) or payload.get("format") != FORMAT or payload.get("version") != VERSION:
        return None

    profile = _safe_profile(payload.get("profile", {}))
    saved = payload.get("saved_ids", [])
    compare = payload.get("compare_ids", [])
    done = payload.get("journey_done", {})
    statuses = payload.get("application_status", {})
    chat = payload.get("chat", [])
    if profile is None or not isinstance(saved, list) or not isinstance(compare, list):
        return None
    if not isinstance(done, dict) or not isinstance(statuses, dict) or not isinstance(chat, list):
        return None
    if len(saved) > 500 or len(compare) > 100 or len(done) > 1000 or len(statuses) > 500 or len(chat) > 100:
        return None

    valid = {str(x) for x in valid_ids}
    safe_saved = list(dict.fromkeys(str(x) for x in saved if str(x) in valid))
    safe_compare = list(dict.fromkeys(str(x) for x in compare if str(x) in valid))[:4]
    safe_done = {}
    for key, value in done.items():
        if not isinstance(key, str) or not isinstance(value, bool) or ":" not in key:
            continue
        sid, task = key.rsplit(":", 1)
        if sid in valid and task.isdigit() and 0 <= int(task) < 15:
            safe_done[f"{sid}:{int(task)}"] = value
    safe_status = {
        str(key): value for key, value in statuses.items()
        if str(key) in valid and value in ALLOWED_STATUSES
    }
    safe_chat = []
    for item in chat:
        if not isinstance(item, dict) or item.get("role") not in {"user", "assistant"}:
            continue
        content = item.get("content")
        if isinstance(content, str) and len(content) <= 4000:
            safe_chat.append({"role": item["role"], "content": content})
    from notification_center import sanitize_notifications
    safe_notifications, safe_notification_event_keys = sanitize_notifications(
        payload.get("notifications", []), payload.get("notification_event_keys", [])
    )
    chosen = str(payload.get("journey_scholarship_id") or "")
    return {
        "profile": profile,
        "saved_ids": safe_saved,
        "compare_ids": safe_compare,
        "journey_done": safe_done,
        "application_status": safe_status,
        "journey_scholarship_id": chosen if chosen in valid else None,
        "chat": safe_chat,
        "notifications": safe_notifications,
        "notification_event_keys": safe_notification_event_keys,
    }
