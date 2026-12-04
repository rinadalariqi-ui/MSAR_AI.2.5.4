from local_assistant import ask_masar

CATALOG = [
    {
        "scholarship_id": "A1", "scholarship_name": "Global Excellence Scholarship",
        "country": "Germany", "university": "Northbridge University", "study_level": "Master",
        "eligible_majors": ["Computer Science", "Artificial Intelligence"],
        "required_documents": ["Transcript", "CV"], "deadline": "2027-03-15",
        "funding_type": "Full", "verification_status": "Demo",
    },
    {
        "scholarship_id": "A2", "scholarship_name": "Future Innovators Award",
        "country": "Canada", "university": "Maple International University", "study_level": "Master",
        "eligible_majors": ["Artificial Intelligence", "Data Science"],
        "required_documents": ["Transcript", "Statement of purpose"], "deadline": "2027-02-20",
        "funding_type": "Full", "verification_status": "Demo",
    },
]


def ask(q, **kwargs):
    base = dict(profile={}, matches=[], catalog=CATALOG, language="ar")
    base.update(kwargs)
    return ask_masar(q, **base)


def test_arabic_faq_recognizes_colloquial_variation():
    answer = ask("اشتي اعرف كيف مسار تختار لي المنح")
    assert "مرحلتين" in answer or "محرك القواعد" in answer


def test_english_faq_responds_in_english():
    answer = ask("How can I save an opportunity?")
    assert "Saved scholarships" in answer


def test_live_catalog_count_is_dynamic():
    answer = ask("كم عدد المنح الموجودة عندكم؟")
    assert "2 سجلاً" in answer


def test_profile_missing_fields_are_read_from_session():
    answer = ask("ما المعلومات الناقصة في ملفي؟", profile={"major": "AI", "gpa": 3.5, "gpa_scale": "4.0"})
    assert "المؤهل الحالي" in answer
    assert "الاسم" in answer


def test_matching_summary_uses_current_results():
    matches = [{"status": "Eligible"}, {"status": "Needs Information"}, {"status": "Not Eligible"}]
    answer = ask("ايش نتائج المطابقة عندي؟", profile={"major": "AI"}, matches=matches)
    assert "1 مستوفاة مبدئياً" in answer
    assert "1 تحتاج معلومات" in answer


def test_named_scholarship_deadline_is_looked_up():
    answer = ask("ما موعد Global Excellence Scholarship؟")
    assert "2027-03-15" in answer
    assert "سجل تجريبي" in answer


def test_named_scholarship_followup_uses_history_context():
    answer = ask(
        "وما المستندات؟",
        history=[{"role": "user", "content": "حدثني عن Global Excellence Scholarship"}],
    )
    assert "Transcript, CV" in answer


def test_scholarship_search_uses_catalog_not_invented_records():
    answer = ask("هل توجد منحة للذكاء الاصطناعي في كندا؟")
    assert "Future Innovators Award" in answer
    assert "Global Excellence Scholarship" not in answer
    assert "تجريبية" in answer


def test_non_matching_catalog_filters_do_not_return_false_matches():
    answer = ask("هل توجد منحة هندسة في اليابان؟")
    assert "لم أجد سجلاً" in answer
    assert "Future Innovators Award" not in answer


def test_demo_catalog_truth_question_is_in_scope():
    answer = ask("هل المنح حقيقية؟")
    assert "سجلاً تجريبياً مصطنعاً" in answer


def test_unknown_question_is_rejected_as_out_of_scope():
    answer = ask("اكتب لي قصيدة عن القمر")
    assert "أنا مساعد **مسار**" in answer
    assert "الأسئلة العامة" in answer


def test_external_questions_are_not_answered():
    for question in (
        "What is IELTS?", "What is the capital of Canada?", "كيف اتعلم بايثون؟",
        "ما حالة الطقس في عدن؟", "اكتب لي قصيدة عن القمر", "اشرح لي الذكاء الاصطناعي",
        "How do I write a CV?", "Tell me about scholarships in general",
    ):
        answer = ask(question)
        assert "MASAR assistant" in answer or "مساعد **مسار**" in answer


def test_supported_platform_question_can_be_followed_up():
    history = [
        {"role": "user", "content": "How does matching work in MASAR?"},
        {"role": "assistant", "content": "Matching uses eligibility rules first."},
    ]
    answer = ask("Tell me more", history=history)
    assert "two stages" in answer


def test_answer_language_follows_the_question_not_only_ui_language():
    answer = ask("How do I change the language in MASAR?", language="ar")
    assert "Use the" in answer and "Arabic and English" in answer


def test_no_api_or_provider_setup_is_needed():
    from pathlib import Path
    import local_assistant
    source = Path(local_assistant.__file__).read_text(encoding="utf-8")
    assert callable(local_assistant.ask_masar)
    assert "GEMINI_API_KEY" not in source
    assert "GROQ_API_KEY" not in source
    assert "OLLAMA_BASE_URL" not in source


def test_privacy_question_is_scoped_to_the_prototype():
    answer = ask("هل بياناتي محفوظة؟")
    assert "لا تحتوي على حسابات" in answer


def test_general_job_matching_question_is_out_of_scope():
    answer = ask("How does job matching work?")
    assert "MASAR assistant" in answer


def test_assistant_explains_its_local_scope_and_no_api_design():
    answer = ask("هل يحتاج مساعد مسار مفتاح API؟")
    assert "دون Gemini أو مفتاح API" in answer
    assert "ليست نموذجاً لغوياً توليدياً عاماً" in answer


def test_named_scholarship_match_explanation_uses_live_eligibility_evidence():
    match = {
        **CATALOG[0],
        "status": "Not Eligible",
        "reasons": ["المؤهل الدراسي متوافق"],
        "missing": ["نتيجة اختبار IELTS غير متوفرة"],
        "failed": ["التخصص (Medicine) لا يطابق التخصصات المسجلة للمنحة"],
    }
    answer = ask(
        "ليش Global Excellence Scholarship غير مناسبة لي؟",
        profile={"major": "Medicine"},
        matches=[match],
    )
    assert "غير مستوفٍ" in answer
    assert "التخصص" in answer
    assert "نتيجة اختبار IELTS غير متوفرة" in answer


def test_catalog_subject_query_does_not_mistake_a_subject_for_a_named_record():
    catalog = [
        {
            "scholarship_id": "GER-AI", "scholarship_name": "AI Research Scholarship",
            "country": "Germany", "university": "Berlin Institute", "study_level": "Master",
            "eligible_majors": ["Artificial Intelligence"], "funding_type": "Full",
            "verification_status": "Demo",
        },
        {
            "scholarship_id": "CAN-AI", "scholarship_name": "Future Innovators Award",
            "country": "Canada", "university": "Maple University", "study_level": "Master",
            "eligible_majors": ["Artificial Intelligence"], "funding_type": "Full",
            "verification_status": "Demo",
        },
    ]
    answer = ask_masar("هل توجد منح للذكاء الاصطناعي في كندا؟", profile={}, matches=[], catalog=catalog)
    assert "Future Innovators Award" in answer
    assert "AI Research Scholarship" not in answer


# Additional boundary, capability, and conversational-quality regression tests.
def test_account_deletion_question_explains_that_prototype_has_no_accounts():
    answer = ask("كيف احذف حسابي؟")
    assert "لا تحتوي على حسابات" in answer
    assert "مسح ملف الجلسة" in answer


def test_colloquial_no_results_question_gets_platform_guidance():
    answer = ask("ليش ما تطلع لي منح؟")
    assert "الملف الأكاديمي" in answer
    assert "الدليل التجريبي" in answer
    assert "عاصمة" not in answer


def test_generic_catalog_question_returns_actual_demo_records():
    answer = ask("ما المنح الموجودة في الدليل؟")
    assert "Global Excellence Scholarship" in answer
    assert "سجلاً تجريبياً" in answer


def test_application_is_not_submitted_by_masar():
    answer = ask("هل اقدر اقدم من هنا؟")
    assert "لا يرسل طلبات التقديم" in answer
    assert "الموقع الرسمي" in answer


def test_upload_capability_is_not_fabricated():
    answer = ask("هل اقدر ارفع سيرتي الذاتية؟")
    assert "غير متاحة في هذا النموذج الأولي" in answer


def test_profile_editing_question_is_recognized_as_platform_help():
    answer = ask("كيف اعدل ملفي؟")
    assert "ملفي الأكاديمي" in answer
    assert "أنا مساعد **مسار**" not in answer


def test_external_country_fact_is_rejected_even_if_country_exists_in_catalog():
    answer = ask("ما هي عاصمة كندا؟")
    assert "الأسئلة العامة" in answer
    assert "Toronto" not in answer


def test_unsupported_in_product_question_is_not_mislabelled_as_external():
    answer = ask("كيف أصدّر تقرير PDF من مسار؟")
    assert "متعلق بمسار" in answer
    assert "غير موثقة" in answer


def test_named_scholarship_lists_are_rendered_as_readable_text():
    answer = ask("ما المستندات المطلوبة لمنحة Global Excellence Scholarship؟")
    assert "Transcript, CV" in answer
    assert '["Transcript"' not in answer


def test_demo_scholarship_open_status_is_never_assumed():
    answer = ask("هل منحة Global Excellence Scholarship مفتوحة؟")
    assert "لا أستطيع تأكيد" in answer
    assert "سجل تجريبي" in answer


def test_mentioning_masar_does_not_unlock_unrelated_world_questions():
    for question in (
        "MASAR, what is the capital of Canada?",
        "في مسار ما هي عاصمة كندا؟",
        "كيف الطقس في مسار؟",
        "What is IELTS in MASAR?",
        "في منصة مسار كيف اكتب قصيدة؟",
    ):
        answer = ask(question)
        assert "MASAR assistant" in answer or "مساعد **مسار**" in answer
        assert "Global Excellence Scholarship" not in answer


def test_known_catalog_record_can_be_asked_about_live_open_status_safely():
    answer = ask("هل منحة Global Excellence Scholarship مفتوحة؟")
    assert "لا أستطيع تأكيد" in answer
    assert "سجل تجريبي" in answer


def test_catalog_search_still_requires_requested_country_and_major_together():
    answer = ask("هل توجد منحة ذكاء اصطناعي في كندا؟")
    assert "Future Innovators Award" in answer
    assert "Global Excellence Scholarship" not in answer


def test_all_guided_starter_and_followup_prompts_are_in_scope():
    prompts = (
        "كيف أبدأ في مسار؟", "ما المعلومات المطلوبة في ملفي؟", "كيف تعمل مطابقة المنح؟",
        "ما المنح الموجودة في الدليل؟", "كيف أعدّل ملفي؟", "ماذا تعني تحتاج معلومات؟",
        "ما معنى مستوفٍ مبدئيًا؟", "كيف أحفظ منحة؟", "كيف أقارن بين المنح؟",
        "كيف أتابع رحلتي؟", "كيف أنزّل نسخة احتياطية؟",
        "How do I get started with MASAR?", "What information does my profile need?",
        "How does matching work?", "What scholarships are in the catalog?",
        "How do I edit my profile?", "What does Needs Information mean?",
        "What does Potentially eligible mean?", "How do I compare scholarships?",
        "How do I save a scholarship?", "How do I track my journey?", "How do I download a backup?",
    )
    for prompt in prompts:
        answer = ask(prompt)
        assert "الأسئلة العامة" not in answer
        assert "unrelated questions" not in answer


def test_saved_scholarship_count_comes_from_current_session():
    answer = ask("كم منحة محفوظة عندي؟", saved_ids=["A1", "A2"])
    assert "2 منحة محفوظة" in answer


def test_comparison_count_uses_selected_items_not_catalog_total():
    answer = ask("كم منحة اخترت للمقارنة؟", compare_ids=["A1", "A2"])
    assert "اخترت حالياً 2 منحة" in answer
    assert "سجلاً" not in answer


def test_journey_progress_uses_current_session_tasks():
    answer = ask("ايش تقدمي في الرحلة؟", journey_done={"A1:0": True, "A1:1": True})
    assert "2 من 15 مهمة" in answer
    assert "13%" in answer
