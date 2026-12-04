import os
import sys
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from data_manager import load_scholarships, validate_catalog


def test_demo_catalog_loads_and_parses_lists():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "masar_scholarships_demo.csv")
    frame = load_scholarships(path)
    assert len(frame) == 40
    assert set(frame.iloc[:20]["gpa_scale"]) == {"4.0"}
    assert set(frame.iloc[20:]["gpa_scale"]) == {"100"}
    assert frame.iloc[20:]["min_gpa"].astype(float).between(0, 100).all()
    assert set(frame["verification_status"]) == {"Demo"}
    assert isinstance(frame.iloc[0]["eligible_majors"], list)


def test_catalog_rejects_duplicate_ids():
    frame = pd.DataFrame({
        "scholarship_id": ["A", "A"], "scholarship_name": ["One", "Two"],
        "country": ["X", "Y"], "university": ["U1", "U2"], "study_level": ["Master", "Master"]
    })
    with pytest.raises(ValueError, match="Duplicate"):
        validate_catalog(frame)


def test_catalog_rejects_missing_required_columns():
    with pytest.raises(ValueError, match="Missing required"):
        validate_catalog(pd.DataFrame({"scholarship_id": ["A"]}))


def test_catalog_rejects_ids_that_duplicate_after_whitespace_trim():
    frame = pd.DataFrame({
        "scholarship_id": ["A", " A "], "scholarship_name": ["One", "Two"],
        "country": ["X", "Y"], "university": ["U1", "U2"], "study_level": ["Master", "Master"]
    })
    with pytest.raises(ValueError, match="Duplicate"):
        validate_catalog(frame)
