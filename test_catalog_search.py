from data_manager import load_scholarships
from catalog_search import search_catalog

CATALOG = load_scholarships('data/masar_scholarships_demo.csv')

def test_catalog_has_arabic_names_and_categories_for_all_records():
    assert len(CATALOG) == 40
    assert CATALOG.scholarship_name_ar.astype(str).str.strip().ne('').all()
    assert CATALOG.category_ar.astype(str).str.strip().ne('').all()
    assert CATALOG.eligible_majors_ar.apply(lambda x: isinstance(x, list) and len(x) > 0).all()

def test_arabic_major_search_finds_exact_related_records():
    assert search_catalog(CATALOG, 'الصيدلة السريرية').scholarship_id.tolist() == ['M033']
    assert 'M001' in search_catalog(CATALOG, 'علوم الحاسوب').scholarship_id.tolist()
    assert 'M029' in search_catalog(CATALOG, 'الأمن السيبراني').scholarship_id.tolist()

def test_arabic_scholarship_name_search():
    assert search_catalog(CATALOG, 'منحة تطوير الصيدلة السريرية').scholarship_id.tolist() == ['M033']
    assert 'M011' in search_catalog(CATALOG, 'ذكاء اصطناعي').scholarship_id.tolist()

def test_english_search_still_works():
    assert 'M033' in search_catalog(CATALOG, 'Clinical Pharmacy').scholarship_id.tolist()
    assert 'M011' in search_catalog(CATALOG, 'AI Research Scholarship').scholarship_id.tolist()
