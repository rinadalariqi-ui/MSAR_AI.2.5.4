from notification_center import add_notification, mark_all_read, unread_count, sanitize_notifications


def add_one(notes=None, keys=None, event_key="profile:25"):
    return add_notification(
        notes or [], keys or [], event_key=event_key,
        title_ar="بداية ممتازة", body_ar="أكملت ربع الملف.",
        title_en="Nice start", body_en="You completed a quarter of your profile.",
        icon="🌱", created_at="2026-12-04T18:00:00",
    )


def test_notification_is_stored_and_unread():
    notes, keys, created = add_one()
    assert created is True
    assert len(notes) == 1
    assert notes[0]["read"] is False
    assert unread_count(notes) == 1
    assert keys == ["profile:25"]


def test_duplicate_event_does_not_create_duplicate_notification():
    notes, keys, _ = add_one()
    notes2, keys2, created = add_one(notes, keys)
    assert created is False
    assert len(notes2) == 1
    assert keys2 == keys


def test_mark_all_read_updates_unread_count():
    notes, _, _ = add_one()
    read_notes = mark_all_read(notes)
    assert read_notes[0]["read"] is True
    assert unread_count(read_notes) == 0


def test_notification_history_is_bounded():
    notes, keys = [], []
    for index in range(50):
        notes, keys, _ = add_one(notes, keys, f"event:{index}")
    assert len(notes) == 40
    assert len(keys) == 50
    assert notes[0]["event_key"] == "event:10"


def test_sanitizer_rejects_malformed_and_preserves_valid_entries():
    valid = {
        "event_key": "profile:50", "title_ar": "وصلت للنصف", "body_ar": "أكمل المتبقي",
        "title_en": "Halfway", "body_en": "Keep going", "icon": "⭐",
        "created_at": "2026-12-04T18:00:00", "read": False,
    }
    safe, keys = sanitize_notifications([valid, {"event_key": "bad", "title_ar": 12}], ["profile:50", None])
    assert safe == [valid]
    assert keys == ["profile:50"]


def test_sanitizer_drops_oversized_content_and_invalid_read_flag():
    bad = {
        "event_key": "e", "title_ar": "x" * 141, "body_ar": "body",
        "title_en": "Title", "body_en": "Body", "icon": "✨",
        "created_at": "now", "read": "false",
    }
    safe, keys = sanitize_notifications([bad], [])
    assert safe == []
    assert keys == []
