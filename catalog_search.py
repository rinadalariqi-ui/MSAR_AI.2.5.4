"""Bilingual scholarship catalog search and display helpers."""
import re
import unicodedata

ARABIC_TO_ENGLISH = {
    "ذكاء اصطناعي": "artificial intelligence", "الذكاء الاصطناعي": "artificial intelligence",
    "علوم البيانات": "data science", "علم البيانات": "data science",
    "علوم الحاسوب": "computer science", "علوم الكمبيوتر": "computer science", "حاسوب": "computer science",
    "تقنية المعلومات": "information technology", "تكنولوجيا المعلومات": "information technology",
    "امن سيبراني": "cybersecurity", "الأمن السيبراني": "cybersecurity", "امن المعلومات": "cybersecurity",
    "هندسة البرمجيات": "software engineering", "برمجة": "software engineering",
    "هندسة الحاسوب": "computer engineering", "الهندسة المدنية": "civil engineering",
    "الهندسة الكهربائية": "electrical engineering", "هندسة": "engineering",
    "طب": "medicine", "الطب": "medicine", "صيدلة": "pharmacy", "الصيدلة": "pharmacy",
    "الصيدلة السريرية": "clinical pharmacy", "تمريض": "nursing", "التمريض": "nursing",
    "صحة عامة": "public health", "الصحة العامة": "public health", "اقتصاد": "economics",
    "الاقتصاد": "economics", "ادارة اعمال": "business administration", "إدارة الأعمال": "business administration",
    "رياضيات": "mathematics", "الرياضيات": "mathematics", "فيزياء": "physics", "الفيزياء": "physics",
    "كيمياء": "chemistry", "الكيمياء": "chemistry", "احياء": "biology", "الأحياء": "biology",
    "زراعة": "agriculture", "الزراعة": "agriculture", "تربية": "education", "التربية": "education",
    "منحة": "scholarship", "منح": "scholarship", "ممولة بالكامل": "full", "تمويل كامل": "full",
}

def _norm(value):
    value = unicodedata.normalize("NFKC", str(value or "")).casefold()
    value = "".join(ch for ch in unicodedata.normalize("NFKD", value) if not unicodedata.combining(ch))
    value = re.sub(r"[إأآٱ]", "ا", value)
    value = re.sub(r"ى", "ي", value)
    value = re.sub(r"\bال(?=[\u0600-\u06ff])", "", value)
    return re.sub(r"\s+", " ", value).strip()

def search_catalog(frame, query):
    """Search Arabic and English names, majors, categories and scholarship metadata."""
    query = _norm(query)
    if not query:
        return frame
    expanded = [query]
    for ar, en in ARABIC_TO_ENGLISH.items():
        normalized_alias = _norm(ar)
        if normalized_alias == query:
            expanded.append(_norm(en))
    searchable = [c for c in (
        "scholarship_name", "scholarship_name_ar", "country", "university", "study_level",
        "eligible_degrees", "eligible_majors", "eligible_majors_ar", "category_ar", "category_en",
        "funding_type", "language", "description", "description_ar", "scholarship_id"
    ) if c in frame.columns]
    values = frame[searchable].fillna("").astype(str).agg(" ".join, axis=1).map(_norm)
    mask = values.map(lambda text: any(term in text for term in expanded))
    return frame.loc[mask]
