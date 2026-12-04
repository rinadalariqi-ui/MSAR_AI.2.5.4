"""Input validation for student profile data.

Student academic averages are entered directly on a 0–100 basis. No GPA
conversion is performed; scholarship thresholds must use the same recorded
basis before the matching engine can compare them.
"""

import math

GPA_MIN = 0.0
GPA_MAX = 100.0
LANGUAGE_LIMITS = {"IELTS": 9.0, "TOEFL": 120.0, "Duolingo English Test": 160.0}


def validate_student(data):
    errors = []

    # New student profiles always use the 100-point basis. The internal field
    # remains for compatibility with existing matching and workspace schemas,
    # but the student is never asked to choose a scale.
    scale = str(data.get("gpa_scale", "100") or "100").strip()
    if scale not in {"100", "100.0"}:
        errors.append("أعد إدخال المعدل الدراسي على أساس 100.")

    raw_gpa = data.get("gpa")
    try:
        if raw_gpa in (None, ""):
            raise ValueError
        gpa = float(raw_gpa)
        if not math.isfinite(gpa):
            errors.append("المعدل الدراسي يجب أن يكون رقماً صالحاً.")
        elif not GPA_MIN <= gpa <= GPA_MAX:
            errors.append("المعدل الدراسي يجب أن يكون بين 0 و100.")
    except (TypeError, ValueError):
        errors.append("أدخل المعدل الدراسي كرقم، مثل 95 أو 87.5.")

    if not str(data.get("full_name", "")).strip():
        errors.append("اسم الطالب مطلوب.")
    if not str(data.get("major", "")).strip():
        errors.append("التخصص مطلوب.")

    test = str(data.get("english_test", "")).strip()
    score = data.get("english_score")
    if test and score not in (None, ""):
        try:
            numeric = float(score)
            if not math.isfinite(numeric) or numeric < 0:
                errors.append("درجة اختبار اللغة يجب أن تكون رقماً موجباً وصالحاً.")
            elif test in LANGUAGE_LIMITS and numeric > LANGUAGE_LIMITS[test]:
                errors.append(f"درجة {test} تتجاوز الحد الأعلى المعروف ({LANGUAGE_LIMITS[test]:g}).")
        except (TypeError, ValueError):
            errors.append("درجة اختبار اللغة غير صالحة.")
    return errors
