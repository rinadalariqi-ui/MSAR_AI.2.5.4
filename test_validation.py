import os
import sys
import math
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from validation import validate_student


@pytest.mark.parametrize("grade", [95, 87.5, 72, 0, 100])
def test_gpa_validation_accepts_values_from_zero_to_one_hundred(grade):
    data = {"full_name": "Student", "major": "Physics", "gpa": grade, "gpa_scale": "100"}
    assert validate_student(data) == []


@pytest.mark.parametrize("grade", [-0.1, 100.1, -1, 101])
def test_gpa_validation_rejects_values_outside_zero_to_one_hundred(grade):
    data = {"full_name": "Student", "major": "Physics", "gpa": grade, "gpa_scale": "100"}
    assert any("بين 0 و100" in error for error in validate_student(data))


@pytest.mark.parametrize("grade", ["abc", None, float("nan"), float("inf"), -float("inf")])
def test_gpa_validation_rejects_non_numeric_or_non_finite_values(grade):
    data = {"full_name": "Student", "major": "Physics", "gpa": grade, "gpa_scale": "100"}
    errors = validate_student(data)
    assert errors
    assert any("المعدل الدراسي" in error for error in errors)


def test_legacy_scale_must_be_reentered_as_100_not_converted():
    data = {"full_name": "Student", "major": "Physics", "gpa": 4.5, "gpa_scale": "4.0"}
    assert any("على أساس 100" in error for error in validate_student(data))


def test_ielts_score_above_nine_is_rejected():
    data = {"full_name": "Student", "major": "Physics", "gpa": 95, "gpa_scale": "100", "english_test": "IELTS", "english_score": 10}
    assert any("IELTS" in error and "9" in error for error in validate_student(data))


def test_duolingo_score_uses_its_own_recorded_scale_without_conversion():
    data = {"full_name": "Student", "major": "Physics", "gpa": 87.5, "gpa_scale": "100", "english_test": "Duolingo English Test", "english_score": 155}
    assert validate_student(data) == []
