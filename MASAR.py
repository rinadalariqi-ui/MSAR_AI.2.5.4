from __future__ import annotations

import json
import re
import hashlib
import html
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from ai_engine import similarity_scores
from data_manager import load_scholarships
from catalog_search import search_catalog
from matching_engine import evaluate
from trust import is_verified_https_url
from validation import validate_student
from workspace import build_workspace, restore_workspace as sanitize_workspace
from local_assistant import ask_masar
from notification_center import add_notification, mark_all_read, unread_count

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "masar_scholarships_demo.csv"

st.set_page_config(
    page_title="MASAR AI | Scholarship Intelligence",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# All personal information is kept in this browser session only. No shared
# profile file, account system, or cross-user persistence is claimed.
TEXT = {
    "en": {
        "nav": ["Home", "Academic profile", "Discover scholarships", "My matches", "Scholarship details", "Journey map", "Compare", "Saved scholarships", "MASAR assistant"],
        "tag": "SCHOLARSHIP INTELLIGENCE PLATFORM",
        "hero": "Your Future Deserves the Right Opportunity.",
        "subhero": "Discover scholarships that match your ambitions, qualifications, and academic journey.",
        "explore": "Explore scholarships", "build": "Start now",
        "demo": "DEMO DATASET · Verify every detail with the official provider before applying.",
        "home": "Your workspace", "welcome": "Welcome back", "start": "Your next step",
        "profile_needed": "Create your academic profile to unlock personalized matching.",
        "profile": "Academic profile", "discover": "Discover opportunities", "matches": "Your matches",
        "journey": "Your journey", "compare": "Compare scholarships", "assistant": "MASAR assistant",
        "count": "Scholarships in catalog", "countries": "Countries", "eligible": "Potentially eligible",
        "saved": "Saved", "completion": "Profile completion", "deadline": "Next listed deadline",
        "search": "Search name, university, country or major", "country": "Country", "degree": "Study level",
        "funding": "Funding", "sort": "Sort by", "all": "All", "relevance": "Best match first", "deadline_filter": "Deadline", "upcoming": "Upcoming", "expired": "Expired", "undated": "No date listed",
        "soon": "Deadline soonest", "name": "Name A–Z", "status": "Eligibility status",
        "any": "Any", "save": "Save", "unsave": "Saved ✓", "details": "View details",
        "add_compare": "Add to comparison", "results": "results", "no_results": "No scholarships match these filters.",
        "profile_intro": "Build your profile in small steps. Your information stays in this session and is not written to a shared server file.",
        "step": "Step", "next": "Continue", "back": "Back", "save_profile": "Save profile",
        "full_name": "Full name", "major": "Major / field of study", "current_degree": "Current qualification",
        "target_degree": "Degree you want to pursue", "gpa": "Academic average", "scale": "Grading scale",
        "english_level": "English proficiency", "test": "Language test", "score": "Test score",
        "target_country": "Preferred country", "interests": "Academic interests", "review": "Review & confirm",
        "personal": "Personal & academic", "education": "Education level", "field": "Major & interests",
        "grades": "Academic average", "language": "Language proficiency",
        "matches_title": "Your scholarship matches", "explain": "Eligibility is checked first. Text similarity only helps rank results; it is never an admission probability.",
        "passed": "Known requirements met", "missing": "Needs verification", "failed": "Requirements not met",
        "why": "Why this match?", "unknown": "Not provided in catalog", "funding_details": "Funding details",
        "requirements": "Eligibility requirements", "documents": "Required documents", "official": "Official application link",
        "verification": "Verification status", "source": "Source", "updated": "Last updated",
        "journey_title": "Your scholarship journey", "journey_desc": "Every station is open. Open a station to go to its related tool, then track the remaining tasks here.",
        "station": ["Academic profile", "Discover opportunities", "Compare & select", "Document preparation", "Application preparation", "Application tracking"],
        "station_desc": ["Complete the academic profile used for matching.", "Explore the catalog and review eligibility evidence.", "Compare funding, requirements and deadlines before choosing.", "Collect the documents listed by the scholarship provider.", "Review the official form and prepare accurate answers.", "Track your own submission status and important dates."],
        "tasks": ["Complete your academic profile", "Review your profile for accuracy", "Search scholarships using relevant filters", "Open the eligibility analysis for promising options", "Compare at least two suitable options", "Select the scholarship you plan to pursue", "Check the official document checklist", "Prepare clear scans of required documents", "Request recommendation letters if required", "Review the official application instructions", "Prepare application responses and essays", "Proofread all information before submission", "Submit through the official provider website yourself", "Save the confirmation or reference number", "Record the status and next follow-up date"],
        "progress": "Journey progress", "station_tasks": "Station tasks", "not_submitted": "Not submitted", "in_progress": "In progress", "submitted": "Submitted by me", "accepted": "Accepted (confirmed)", "rejected": "Not selected (confirmed)",
        "status_note": "Only update an application outcome when you have received an official confirmation. MASAR does not submit applications.",
        "compare_title": "Scholarship comparison", "choose_compare": "Choose scholarships to compare",
        "assistant_title": "Ask MASAR", "assistant_hint": "Ask about catalog entries, eligibility, documents, deadlines, or your next step.",
        "suggestions": ["How does matching work?", "What information is missing from my profile?", "How should I start my journey?"],
        "send": "Send", "clear": "Clear conversation", "not_found": "I could not verify that from the current catalog, so I won't guess.",
        "not_auth": "No account or sign-in system is implemented. This prototype stores profile, progress and in-app notifications only in the active session.",
        "save_profile_success": "Your profile is saved for this session.", "profile_saved": "Profile ready",
        "no_profile": "Create your academic profile first.", "no_deadline": "No deadline recorded",
        "select_scholarship": "Select a scholarship", "all_fields": "All fields", "major_filter": "Major",
        "details_page": "Scholarship intelligence", "overview": "Overview", "match_score": "Text similarity (not admission chance)",
        "not_demo": "Demo record — not verified for real applications.", "logout_clear": "Clear session profile",
        "backup": "Download workspace backup", "restore": "Restore workspace backup",
        "backup_help": "Export your profile, saved scholarships, journey progress and in-app notifications to a JSON file. Keep it somewhere private.",
        "restore_success": "Workspace restored for this session.", "restore_error": "This backup file is invalid or incompatible.",
        "journey_done": "Completed", "journey_current": "Current station", "journey_up_next": "Up next",
        "station_progress": "Station progress", "overall_progress": "Overall journey progress",
        "top_matches": "Recommended next opportunities", "continue_journey": "Continue your journey",
        "compare_limit": "Compare up to four scholarships at a time.", "no_deadline_short": "No deadline listed",
        "catalog_notice": "The catalog contains synthetic demo records. Do not use it to make real application decisions.",
        "notifications": "Notifications", "notification_center": "Your progress updates",
        "no_notifications": "No updates yet. Your achievements and next steps will appear here.",
        "mark_read": "Mark all as read", "clear_notifications": "Clear notifications",
        "unread": "unread", "motivation_title": "A little encouragement",
    },
    "ar": {
        "nav": ["الرئيسية", "ملفي الأكاديمي", "استكشاف المنح", "المنح المناسبة لي", "تفاصيل المنحة", "خريطة مساري", "المقارنة", "المنح المحفوظة", "مساعد MASAR"],
        "tag": "منصة ذكاء المنح الدراسية",
        "hero": "مستقبلك يستحق الفرصة المناسبة.",
        "subhero": "اكتشف المنح التي تتوافق مع طموحاتك ومؤهلاتك ورحلتك الأكاديمية.",
        "explore": "استكشف المنح", "build": "ابدأ الآن",
        "demo": "بيانات تجريبية · تحقق من كل معلومة لدى الجهة الرسمية قبل التقديم.",
        "home": "مساحة الطالب", "welcome": "مرحباً بعودتك", "start": "خطوتك التالية",
        "profile_needed": "أنشئ ملفك الأكاديمي لتفعيل المطابقة الشخصية.",
        "profile": "الملف الأكاديمي", "discover": "اكتشاف الفرص", "matches": "المنح المناسبة",
        "journey": "رحلتي", "compare": "مقارنة المنح", "assistant": "مساعد MASAR",
        "count": "منحة في الدليل", "countries": "الدول", "eligible": "مستوفاة مبدئياً",
        "saved": "محفوظة", "completion": "اكتمال الملف", "deadline": "أقرب موعد مسجل",
        "search": "ابحث بالاسم أو الجامعة أو الدولة أو التخصص", "country": "الدولة", "degree": "المرحلة الدراسية",
        "funding": "التمويل", "sort": "ترتيب حسب", "all": "الكل", "relevance": "الأكثر توافقاً", "deadline_filter": "الموعد النهائي", "upcoming": "قادمة", "expired": "منتهية", "undated": "بدون موعد",
        "soon": "أقرب موعد", "name": "الاسم أ–ي", "status": "حالة الأهلية",
        "any": "الكل", "save": "حفظ", "unsave": "محفوظة ✓", "details": "عرض التفاصيل",
        "add_compare": "أضف للمقارنة", "results": "نتيجة", "no_results": "لا توجد منح تطابق خيارات البحث.",
        "profile_intro": "أنشئ ملفك على خطوات بسيطة. تبقى بياناتك في جلسة الاستخدام الحالية ولا تُكتب في ملف مشترك على الخادم.",
        "step": "الخطوة", "next": "التالي", "back": "السابق", "save_profile": "حفظ الملف",
        "full_name": "الاسم الكامل", "major": "التخصص / المجال", "current_degree": "المؤهل الحالي",
        "target_degree": "المرحلة التي تريد دراستها", "gpa": "المعدل الدراسي", "scale": "مقياس المعدل",
        "english_level": "مستوى الإنجليزية", "test": "اختبار اللغة", "score": "درجة الاختبار",
        "target_country": "الدولة المفضلة", "interests": "الاهتمامات الأكاديمية", "review": "مراجعة وتأكيد",
        "personal": "البيانات الشخصية والأكاديمية", "education": "المؤهل الدراسي", "field": "التخصص والاهتمامات",
        "grades": "المعدل الدراسي", "language": "إتقان اللغة",
        "matches_title": "المنح المناسبة لملفك", "explain": "نفحص الأهلية أولاً. التشابه النصي يساعد في ترتيب النتائج فقط، ولا يمثل احتمال القبول.",
        "passed": "شروط معروفة مستوفاة", "missing": "تحتاج إلى تحقق", "failed": "شروط غير مستوفاة",
        "why": "لماذا ظهرت هذه النتيجة؟", "unknown": "غير متوفر في الدليل", "funding_details": "تفاصيل التمويل",
        "requirements": "شروط الأهلية", "documents": "المستندات المطلوبة", "official": "رابط التقديم الرسمي",
        "verification": "حالة التحقق", "source": "المصدر", "updated": "آخر تحديث",
        "journey_title": "خريطة رحلتك نحو الفرصة", "journey_desc": "جميع المحطات متاحة للفتح. افتح أي محطة للانتقال إلى أداتها المرتبطة، ثم تابع إنجاز المهام من هنا.",
        "station": ["الملف الأكاديمي", "اكتشاف الفرص", "المقارنة والاختيار", "تجهيز المستندات", "تجهيز الطلب", "متابعة الطلب"],
        "station_desc": ["أكمل الملف الأكاديمي الذي سيُستخدم في المطابقة.", "استكشف الدليل وراجع أدلة الأهلية.", "قارن التمويل والشروط والمواعيد قبل الاختيار.", "اجمع المستندات المذكورة من الجهة المانحة.", "راجع النموذج الرسمي وجهّز إجابات دقيقة.", "تابع حالة طلبك والمواعيد بنفسك."],
        "tasks": ["أكمل ملفك الأكاديمي", "راجع دقة بيانات الملف", "ابحث عن المنح باستخدام الفلاتر", "افتح تحليل الأهلية للفرص المناسبة", "قارن بين فرصتين مناسبتين على الأقل", "حدد المنحة التي ترغب في التقديم لها", "راجع قائمة المستندات الرسمية", "جهّز نسخاً واضحة من المستندات", "اطلب خطابات التوصية إذا كانت مطلوبة", "راجع تعليمات التقديم الرسمية", "جهّز إجابات الطلب والمقالات", "دقق جميع البيانات قبل الإرسال", "أرسل الطلب بنفسك عبر موقع الجهة الرسمية", "احتفظ برسالة التأكيد أو رقم الطلب", "سجّل الحالة وموعد المتابعة التالي"],
        "progress": "تقدم الرحلة", "station_tasks": "مهام المحطة", "not_submitted": "لم يُرسل", "in_progress": "قيد التجهيز", "submitted": "أُرسل بواسطتي", "accepted": "مقبول (بتأكيد رسمي)", "rejected": "لم يتم الاختيار (بتأكيد رسمي)",
        "status_note": "حدّث نتيجة الطلب فقط بعد استلام تأكيد رسمي. MASAR لا يرسل طلبات التقديم.",
        "compare_title": "مقارنة المنح", "choose_compare": "اختر المنح التي تريد مقارنتها",
        "assistant_title": "اسأل MASAR", "assistant_hint": "اسأل عن بيانات الدليل أو الأهلية أو المستندات أو المواعيد أو خطوتك التالية.",
        "suggestions": ["كيف تعمل المطابقة؟", "ما المعلومات الناقصة في ملفي؟", "كيف أبدأ رحلتي؟"],
        "send": "إرسال", "clear": "مسح المحادثة", "not_found": "لم أتمكن من التحقق من ذلك في الدليل الحالي، لذلك لن أخمّن.",
        "not_auth": "لا يوجد نظام حسابات أو تسجيل دخول في هذه النسخة. يُحفظ الملف والتقدم والإشعارات داخل جلسة الاستخدام الحالية فقط.",
        "save_profile_success": "تم حفظ ملفك في الجلسة الحالية.", "profile_saved": "الملف جاهز",
        "no_profile": "أنشئ ملفك الأكاديمي أولاً.", "no_deadline": "لا يوجد موعد مسجل",
        "select_scholarship": "اختر منحة", "all_fields": "كل التخصصات", "major_filter": "التخصص",
        "details_page": "ذكاء المنح", "overview": "نظرة عامة", "match_score": "التشابه النصي (ليس احتمال قبول)",
        "not_demo": "سجل تجريبي — غير متحقق للتقديم الفعلي.", "logout_clear": "مسح ملف الجلسة",
        "backup": "تنزيل نسخة احتياطية لمساحتي", "restore": "استعادة نسخة احتياطية",
        "backup_help": "صدّر ملفك الأكاديمي والمنح المحفوظة وتقدم الرحلة والإشعارات إلى ملف JSON. احتفظ به في مكان خاص.",
        "restore_success": "تمت استعادة بيانات المساحة لهذه الجلسة.", "restore_error": "ملف النسخة الاحتياطية غير صالح أو غير متوافق.",
        "journey_done": "مكتملة", "journey_current": "المحطة الحالية", "journey_up_next": "المحطة التالية",
        "station_progress": "إنجاز المحطة", "overall_progress": "التقدم الإجمالي للرحلة",
        "top_matches": "فرص مقترحة للخطوة التالية", "continue_journey": "تابع رحلتك",
        "compare_limit": "يمكنك مقارنة أربع منح كحد أقصى في المرة الواحدة.", "no_deadline_short": "لا يوجد موعد مسجل",
        "catalog_notice": "يحتوي الدليل على سجلات تجريبية مصطنعة. لا تستخدمه لاتخاذ قرارات تقديم فعلية.",
        "notifications": "الإشعارات", "notification_center": "تحديثات تقدمك",
        "no_notifications": "لا توجد تحديثات بعد. ستظهر إنجازاتك وخطواتك التالية هنا.",
        "mark_read": "تحديد الكل كمقروء", "clear_notifications": "مسح الإشعارات",
        "unread": "غير مقروء", "motivation_title": "رسالة تشجيعية",
    },
}

def tr(key):
    return TEXT[st.session_state.get("lang", "ar")].get(key, key)

def term(en, ar):
    return ar if st.session_state.get("lang", "ar") == "ar" else en

def init_state():
    defaults = {
        "lang": "ar", "nav_page": None, "pending_nav_index": None,
        "active_page_index": None, "page_history": [],
        "profile_saved_notice": False, "profile": {}, "profile_step": 0, "saved_ids": [],
        "compare_ids": [], "selected_id": None, "journey_station": 0,
        "notifications": [], "notification_event_keys": [],
        "journey_done": {}, "journey_scholarship_id": None, "journey_return_station": None, "application_status": {}, "chat": [],
        "discover_filters": {"query": "", "country": None, "degree": None, "funding": None, "major": None, "deadline": None, "sort": None},
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

def request_navigation(page_index: int, *, remember: bool = True):
    """Navigate to a page and keep a real in-app back stack.

    Page state is also written to the URL. Streamlit reruns when browser
    history changes the query string, allowing Back/Forward on desktop and
    mobile browsers to restore the corresponding page.
    """
    target = int(page_index)
    current = st.session_state.get("active_page_index")
    if current == 1:
        persist_profile_step_state()
    elif current == 2:
        save_discovery_filters()
    if remember and current is not None and target != current:
        history = list(st.session_state.get("page_history", []))
        if not history or history[-1] != current:
            history.append(current)
        st.session_state.page_history = history[-30:]
    st.session_state["pending_nav_index"] = target
    try:
        st.query_params["page"] = str(target)
    except Exception:
        # Session navigation still works on older supported Streamlit builds.
        pass
    st.rerun()


def profile_completion_score(profile_data):
    """Return a transparent completion percentage for the student's profile."""
    if not profile_data:
        return 0
    checks = {
        "full_name": bool(str(profile_data.get("full_name", "")).strip()),
        "target_country": bool(profile_data.get("target_country")),
        "degree_level": bool(profile_data.get("degree_level")),
        "preferred_study_level": bool(profile_data.get("preferred_study_level")),
        "major": bool(str(profile_data.get("major", "")).strip()),
        # Interests are explicitly optional in the wizard, so they do not lower completion.
        "gpa": profile_data.get("gpa") is not None and profile_data.get("gpa") != "",
        "english_level": bool(profile_data.get("english_level")),
    }
    return round(sum(checks.values()) / len(checks) * 100)


def add_masar_notification(event_key, title_ar, body_ar, title_en, body_en, icon="✨", show_toast=True):
    """Store a bilingual in-app notification and optionally show a one-time toast."""
    current, keys, created = add_notification(
        st.session_state.get("notifications", []),
        st.session_state.get("notification_event_keys", []),
        event_key=event_key,
        title_ar=title_ar,
        body_ar=body_ar,
        title_en=title_en,
        body_en=body_en,
        icon=icon,
    )
    st.session_state.notifications = current
    st.session_state.notification_event_keys = keys
    if created and show_toast:
        lang = st.session_state.get("lang", "ar")
        title = title_ar if lang == "ar" else title_en
        body = body_ar if lang == "ar" else body_en
        try:
            st.toast(f"{title} · {body}", icon=icon)
        except Exception:
            # Notification history remains available even on older UI runtimes.
            pass
    return created


def profile_fingerprint(profile_data):
    packed = json.dumps(profile_data or {}, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(packed.encode("utf-8")).hexdigest()[:16]


def notify_profile_progress(profile_data):
    """Celebrate profile completion milestones without repeating old notices."""
    score = profile_completion_score(profile_data)
    milestones = [
        (25, "بداية ممتازة!", "أنجزت ربع ملفك الأكاديمي تقريبًا. أكمل البيانات المتبقية خطوة بخطوة.", "Nice start!", "You have completed about a quarter of your academic profile. Keep going step by step.", "🌱"),
        (50, "أنت في منتصف الطريق!", "وصلت إلى 50٪ من ملفك. بقيت بعض التفاصيل، وواصل بنفس الوتيرة.", "Halfway there!", "Your profile is 50% complete. A few details remain. Keep the momentum.", "⭐"),
        (75, "تقدم رائع!", "أكملت 75٪ من ملفك الأكاديمي. لم يتبقَّ إلا القليل.", "Great progress!", "You have completed 75% of your academic profile. Just a little more to go.", "🚀"),
        (100, "ممتاز! ملفك مكتمل", "اكتملت بيانات ملفك الأكاديمي. راجعها واحفظها لتستكشف المنح المناسبة.", "Excellent! Your profile is complete", "Your academic profile is complete. Review and save it to explore matching scholarships.", "🏆"),
    ]
    event_keys = set(st.session_state.get("notification_event_keys", []))
    due = [item for item in milestones if score >= item[0] and f"profile-progress:{item[0]}" not in event_keys]
    if due:
        # A single update can cross several thresholds (for example, after restoring a backup).
        # Show the highest achieved milestone only, preventing a burst of notifications.
        for missed in due[:-1]:
            st.session_state.notification_event_keys.append(f"profile-progress:{missed[0]}")
        threshold, title_ar, body_ar, title_en, body_en, icon = due[-1]
        add_masar_notification(f"profile-progress:{threshold}", title_ar, body_ar, title_en, body_en, icon)


def notify_journey_progress(scholarship_id, completed_count, total_count=15):
    """Send one encouragement for each journey progress milestone."""
    if not scholarship_id or total_count <= 0:
        return
    percent = round(completed_count / total_count * 100)
    milestones = [
        (20, "أحسنت! بدأت رحلتك تتحرك", "أنجزت أكثر من 20٪ من مهامك. تابع المهمة التالية.", "Well done! Your journey is moving", "You have completed more than 20% of your tasks. Keep going.", "🌱"),
        (40, "تقدم جميل!", "وصلت إلى 40٪ من خطة الرحلة. استمر، خطوة وراء خطوة.", "Good progress!", "You have reached 40% of your journey plan. One step at a time.", "⭐"),
        (60, "أنت تتقدم بثبات", "أنجزت 60٪ من المهام. راجع المتبقي وحدد خطوتك التالية.", "Steady progress", "You have completed 60% of your tasks. Review what remains and choose your next step.", "🚀"),
        (80, "اقتربت من إكمال الخطة!", "بقي جزء بسيط من مهام الرحلة. أكملها بالترتيب المناسب لك.", "Nearly there!", "Only a small part of your journey plan remains. Finish it at your own pace.", "💪"),
        (100, "إنجاز رائع!", "أكملت جميع مهام خطة الرحلة المسجلة. احتفظ بتحديثاتك وتابع أي مواعيد رسمية.", "Outstanding achievement!", "You completed all tasks in this journey plan. Keep your records and follow official deadlines.", "🏆"),
    ]
    event_keys = set(st.session_state.get("notification_event_keys", []))
    due = [item for item in milestones if percent >= item[0] and f"journey-progress:{scholarship_id}:{item[0]}" not in event_keys]
    if due:
        for missed in due[:-1]:
            st.session_state.notification_event_keys.append(f"journey-progress:{scholarship_id}:{missed[0]}")
        threshold, title_ar, body_ar, title_en, body_en, icon = due[-1]
        add_masar_notification(
            f"journey-progress:{scholarship_id}:{threshold}",
            title_ar, body_ar, title_en, body_en, icon,
        )


def save_discovery_filters():
    """Copy temporary widget values to durable session keys between pages."""
    values = dict(st.session_state.get("discover_filters", {}))
    widget_keys = {
        "query": "_discover_query", "country": "_discover_country",
        "degree": "_discover_degree", "funding": "_discover_funding",
        "major_label": "_discover_major", "category": "_discover_category", "deadline": "_discover_deadline",
        "sort": "_discover_sort",
    }
    for field, widget_key in widget_keys.items():
        if widget_key in st.session_state:
            values[field] = st.session_state[widget_key]
    st.session_state.discover_filters = values


def persist_profile_step_state():
    """Persist the visible profile-step controls before any page rerun.

    The wizard intentionally uses ordinary Streamlit widgets instead of forms:
    edits are saved to the session on change, so switching pages or using the
    browser Back button does not discard a partially completed step.
    """
    idx = int(st.session_state.get("profile_step", 0))
    profile_data = dict(st.session_state.get("profile", {}))

    if idx == 0:
        if "_profile_full_name" in st.session_state:
            profile_data["full_name"] = str(st.session_state["_profile_full_name"] or "").strip()
        if "_profile_target_country" in st.session_state:
            profile_data["target_country"] = st.session_state["_profile_target_country"]
    elif idx == 1:
        if "_profile_degree_level" in st.session_state:
            profile_data["degree_level"] = st.session_state["_profile_degree_level"]
        if "_profile_preferred_study_level" in st.session_state:
            profile_data["preferred_study_level"] = st.session_state["_profile_preferred_study_level"]
    elif idx == 2:
        if "_profile_major" in st.session_state:
            profile_data["major"] = str(st.session_state["_profile_major"] or "").strip()
        if "_profile_interests" in st.session_state:
            profile_data["interests"] = str(st.session_state["_profile_interests"] or "").strip()
    elif idx == 3:
        if "_profile_gpa" in st.session_state:
            raw_gpa = st.session_state["_profile_gpa"]
            profile_data["gpa"] = float(raw_gpa) if raw_gpa not in (None, "") else None
            profile_data["gpa_scale"] = "100"
            profile_data.pop("gpa_needs_update", None)
    elif idx == 4:
        if "_profile_english_level" in st.session_state:
            profile_data["english_level"] = st.session_state["_profile_english_level"]
        if "_profile_english_test" in st.session_state:
            test = st.session_state["_profile_english_test"]
            profile_data["english_test"] = test
            score = st.session_state.get("_profile_english_score")
            profile_data["english_score"] = float(score) if test and score not in (None, "") else None

    st.session_state.profile = profile_data
    notify_profile_progress(profile_data)


def preserve_current_page_inputs():
    """Callback used before sidebar navigation changes the rendered page."""
    current = st.session_state.get("active_page_index")
    if current == 1:
        persist_profile_step_state()
    elif current == 2:
        save_discovery_filters()


def mark_journey_task(scholarship_id, task_id, completed=True):
    """Update one task in the journey belonging to a specific scholarship."""
    if scholarship_id in (None, ""):
        return
    progress = dict(st.session_state.get("journey_done", {}))
    task_key = f"{scholarship_id}:{int(task_id)}"
    was_completed = bool(progress.get(task_key, False))
    progress[task_key] = bool(completed)
    st.session_state.journey_done = progress
    if completed and not was_completed:
        task_index = int(task_id)
        if 0 <= task_index < len(TEXT["ar"]["tasks"]):
            add_masar_notification(
                f"journey-task:{scholarship_id}:{task_index}",
                "أحسنت! أنجزت خطوة", f"اكتملت مهمة: {TEXT['ar']['tasks'][task_index]}. تابع بقية الخطة بهدوء.",
                "Nice work! Task completed", f"Completed: {TEXT['en']['tasks'][task_index]}. Continue through the rest of your plan.", "✅",
            )


def open_journey_station(station_index, scholarship_id=None):
    """Open the real app destination associated with a journey station.

    Stations 1–3 lead to profile, discovery and comparison. Document and
    application preparation open the selected scholarship details page, with
    a return action to the same journey station. Tracking opens the journey
    checklist and status controls directly.
    """
    index = int(station_index)
    if not 0 <= index < 6:
        return
    st.session_state.journey_station = index
    if scholarship_id not in (None, ""):
        st.session_state.journey_scholarship_id = str(scholarship_id)
    routes = {0: 1, 1: 2, 2: 6, 3: 4, 4: 4, 5: 5}
    if index in (3, 4):
        chosen = st.session_state.get("journey_scholarship_id")
        if chosen:
            st.session_state.selected_id = str(chosen)
        st.session_state.journey_return_station = index
    else:
        st.session_state.journey_return_station = None
    request_navigation(routes[index])


init_state()
_previous_active_page = st.session_state.get("active_page_index")
if _previous_active_page == 1:
    persist_profile_step_state()
elif _previous_active_page == 2:
    save_discovery_filters()
# A profile left in an older running session may still contain a 4.0/5.0 GPA.
# Clear only that value and ask the student to re-enter it on the new 100 basis.
_existing_profile = st.session_state.get("profile", {})
if _existing_profile and _existing_profile.get("gpa") not in (None, ""):
    _existing_scale = str(_existing_profile.get("gpa_scale", "100"))
    if _existing_scale not in {"100", "100.0"}:
        _existing_profile["gpa"] = None
        _existing_profile["gpa_scale"] = "100"
        _existing_profile["gpa_needs_update"] = True
        st.session_state.profile = _existing_profile
rtl = st.session_state.lang == "ar"
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap');
:root{{--ink:#201b2b;--muted:#777184;--purple:#7052a0;--purple-deep:#35234f;--mint:#24a786;--mint-soft:#e5f6f0;--lilac:#f0eafa;--paper:#f7f7fb;--line:#e9e6f0;}}
html,body,[class*="css"]{{font-family:{"'IBM Plex Sans Arabic'" if rtl else "'DM Sans'"},sans-serif;}}
.stApp{{background:radial-gradient(ellipse at 85% 0%,#eee8fa 0,transparent 32%),linear-gradient(180deg,#faf9fd 0%,#f5f7fa 100%);color:var(--ink);}}
[data-testid="stSidebar"]{{background:linear-gradient(165deg,#21172f 0%,#34234b 55%,#24483f 125%);border-right:1px solid #ffffff12;}}
[data-testid="stSidebar"] *{{color:#f8f5fc;}}
[data-testid="stSidebar"] [data-testid="stRadio"] label{{padding:10px 13px;border-radius:13px;margin:3px 0;transition:all .18s ease;}}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{{background:#ffffff14;transform:translateX(2px);}}
[data-testid="stSidebar"] [data-testid="stRadio"] [aria-checked="true"]{{background:linear-gradient(90deg,#7052a055,#24a78633);border:1px solid #ffffff20;}}
.block-container{{max-width:1480px;padding-top:2.2rem;padding-bottom:3.5rem;}}
.hero{{background:radial-gradient(circle at 80% 25%,#24a7863a,transparent 27%),radial-gradient(circle at 12% 0%,#a88bd344,transparent 32%),linear-gradient(125deg,#261b39 0%,#493267 57%,#315f55 120%);color:#fff;border:1px solid #ffffff18;border-radius:30px;padding:clamp(30px,5vw,66px);position:relative;overflow:hidden;box-shadow:0 24px 70px #35234f22;margin-bottom:25px;}}
.hero:after{{content:"";position:absolute;width:380px;height:380px;border:1px solid #ffffff20;border-radius:50%;right:-110px;top:-200px;box-shadow:0 0 0 34px #ffffff08,0 0 0 72px #ffffff06,0 0 0 112px #ffffff04;}}
.hero>*{{position:relative;z-index:1;}}.hero-layout{{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(230px,.8fr);gap:24px;align-items:center;}}
.hero-art{{min-height:220px;display:grid;place-items:center;position:relative;}}.hero-art svg{{width:min(100%,350px);height:auto;filter:drop-shadow(0 20px 35px #120b1e55);}}
.hero-orbit{{position:absolute;width:220px;height:220px;border:1px solid #ffffff27;border-radius:50%;animation:masarFloat 9s ease-in-out infinite;}}
@keyframes masarFloat{{0%,100%{{transform:translateY(0) rotate(0)}}50%{{transform:translateY(-9px) rotate(5deg)}}}}
.eyebrow{{display:inline-flex;align-items:center;gap:8px;border:1px solid #ffffff35;background:#ffffff12;border-radius:99px;padding:8px 13px;font-size:11px;letter-spacing:1.1px;font-weight:800;backdrop-filter:blur(8px);}}
.hero-tag{{color:#aee8d5;letter-spacing:2px;font-size:11px;font-weight:800;text-transform:uppercase;}}
.hero h1{{font-size:clamp(31px,4vw,56px);line-height:1.16;font-weight:800;max-width:820px;margin:14px 0;letter-spacing:-1.3px;}}
.hero p{{font-size:clamp(14px,1.4vw,18px);color:#eee8f5;max-width:680px;line-height:1.9;}}
.panel,.metric,.scholarship{{background:rgba(255,255,255,.86);border:1px solid var(--line);border-radius:22px;box-shadow:0 10px 35px #2c21400a;backdrop-filter:blur(12px);}}
.panel{{padding:22px 24px;margin-bottom:13px;}}.metric{{padding:18px 20px;min-height:112px;transition:transform .2s ease,box-shadow .2s ease;}}.metric:hover,.scholarship:hover{{transform:translateY(-3px);box-shadow:0 18px 42px #2c214018;}}
.metric b{{font-size:30px;color:#4b356b;display:block;letter-spacing:-1px;}}.metric span{{font-size:13px;color:var(--muted);}}
.kicker,.section-kicker{{font-size:11px;color:#8a7b9e;font-weight:800;letter-spacing:1.2px;text-transform:uppercase;}}
.scholarship{{padding:20px 22px;margin:12px 0;transition:all .2s ease;}}.pill,.score-chip{{display:inline-flex;align-items:center;border-radius:99px;padding:6px 11px;background:#e9f7f2;color:#18775f;font-size:11px;font-weight:800;}}
.score-chip{{background:#f0eafa;color:#62468a;}}.note{{background:linear-gradient(100deg,#f0eafa,#e8f7f1);border:1px solid #e5e0ed;border-radius:16px;padding:14px 17px;color:#51475e;font-size:13px;}}
.road-wrap{{background:linear-gradient(135deg,#f7f3fc,#edf8f4);border:1px solid #e8e3ef;border-radius:25px;padding:17px;overflow:hidden;}}.road-svg{{width:100%;height:auto;display:block;}}
.station-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:13px;margin-top:15px;}}.station-card{{background:#fff;border:1px solid #e8e3ef;border-radius:19px;padding:16px;min-height:118px;transition:all .2s ease;}}.station-card:hover{{transform:translateY(-3px);box-shadow:0 12px 30px #33234b12;}}.station-card.complete{{border-color:#b9dfd0;background:linear-gradient(145deg,#fff,#f0faf6);}}.station-card.active{{border:2px solid #7052a0;box-shadow:0 10px 25px #7052a01a;}}
.station-num{{width:32px;height:32px;border-radius:11px;display:inline-flex;align-items:center;justify-content:center;background:#eee8f8;color:#5a407e;font-weight:800;margin-bottom:9px;}}
.progress-ring{{width:112px;height:112px;border-radius:50%;display:grid;place-items:center;background:conic-gradient(#24a786 var(--progress),#eeeaf3 0);position:relative;}}.progress-ring:before{{content:"";position:absolute;inset:9px;background:#fff;border-radius:50%;}}.progress-ring strong{{position:relative;font-size:24px;color:#4b356b;}}
div.stButton>button,div.stDownloadButton>button{{border-radius:13px;border:1px solid #e5e0eb;min-height:44px;font-weight:700;transition:all .18s ease;background:#fff;}}div.stButton>button:hover,div.stDownloadButton>button:hover{{border-color:#8b70b1;transform:translateY(-1px);box-shadow:0 8px 20px #35234f12;}}div.stButton>button[kind="primary"]{{background:linear-gradient(105deg,#62458d,#7052a0 55%,#258d75);color:#fff;border:0;box-shadow:0 8px 20px #5a407e28;}}
.stProgress>div>div>div>div{{background:linear-gradient(90deg,#7052a0,#24a786);}}[data-testid="stMetric"]{{background:#fff;padding:13px 15px;border:1px solid var(--line);border-radius:16px;}}
[data-testid="stChatMessage"]{{border:1px solid #e9e4ef;border-radius:18px;background:#fff;padding:13px 16px;}}[data-testid="stChatInput"]{{border-radius:16px;}}
input,textarea,[data-baseweb="select"]>div{{border-radius:12px!important;}}hr{{border-color:#e9e5ef;}}
@media(max-width:760px){{.station-grid{{grid-template-columns:repeat(2,minmax(0,1fr));}}.hero{{padding:27px 22px;border-radius:22px;}}.panel{{padding:16px;}}.hero-layout{{grid-template-columns:1fr;}}.hero-art{{min-height:145px;}}.hero-art svg{{max-width:235px;}}}}
@media(max-width:480px){{.station-grid{{grid-template-columns:1fr;}}.block-container{{padding-left:1rem;padding-right:1rem;}}}}
@media(prefers-reduced-motion:reduce){{*,*::before,*::after{{animation-duration:.01ms!important;animation-iteration-count:1!important;scroll-behavior:auto!important;transition-duration:.01ms!important;}}}}
*:focus-visible{{outline:3px solid #24a786!important;outline-offset:3px!important;}}button,[role='button']{{min-height:42px;}}

/* MASAR FUTURE / 3D visual refresh */
:root{{--ink:#f4f0fb;--muted:#b8adc9;--purple:#a78bfa;--mint:#45e0b1;--line:#ffffff20;}}
.stApp{{background:radial-gradient(ellipse at 82% 3%,#56358a66 0,transparent 31%),radial-gradient(ellipse at 5% 48%,#087b6655 0,transparent 28%),linear-gradient(145deg,#0b0912 0%,#171022 48%,#0c1718 100%);color:#f4f0fb;}}
.stApp:before{{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.12;background-image:radial-gradient(#c5a8ff .7px,transparent .7px);background-size:29px 29px;}}
[data-testid="stHeader"]{{background:transparent;}}
[data-testid="stSidebar"]{{background:linear-gradient(165deg,#100b1b 0%,#241638 58%,#103a34 125%);border-right:1px solid #ffffff18;box-shadow:12px 0 50px #0005;}}
[data-testid="stSidebar"] [data-testid="stRadio"] label{{border-radius:13px;margin:3px 0;transition:all .22s ease;}}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{{background:#ffffff14;transform:translateX(3px);}}
[data-testid="stSidebar"] [data-testid="stRadio"] [aria-checked="true"]{{background:linear-gradient(100deg,#8b5cf655,#20c99733);border:1px solid #b99aff55;box-shadow:inset 3px 0 #a78bfa,0 8px 25px #0003;}}
.block-container{{max-width:1520px;padding-top:2rem;padding-bottom:3.5rem;position:relative;z-index:1;}}
.hero{{background:radial-gradient(circle at 76% 46%,#20d6a544,transparent 23%),radial-gradient(circle at 18% 5%,#a78bfa66,transparent 35%),linear-gradient(125deg,#160f25 0%,#30204a 52%,#10483e 125%);border:1px solid #ffffff25;border-radius:32px;box-shadow:0 28px 90px #05030b99,inset 0 1px #ffffff24;isolation:isolate;}}
.hero:before{{content:"";position:absolute;inset:0;background:linear-gradient(115deg,transparent 30%,#ffffff0c 48%,transparent 66%);transform:translateX(-100%);animation:masarSweep 9s ease-in-out infinite;z-index:-1;}}
@keyframes masarSweep{{0%,55%{{transform:translateX(-100%)}}85%,100%{{transform:translateX(100%)}}}}
.hero-art{{perspective:900px;min-height:250px;}}.hero-art svg{{filter:drop-shadow(0 25px 42px #05030bcc);animation:masarFloat 7s ease-in-out infinite;transform-style:preserve-3d;}}
.hero-orbit{{width:230px;height:230px;border:1px solid #7ef5d677;box-shadow:0 0 28px #37e6b322,inset 0 0 26px #37e6b322;transform:rotateX(68deg) rotateZ(-22deg);animation:masarOrbit 18s linear infinite;}}
.hero-orbit:before,.hero-orbit:after{{content:"";position:absolute;width:9px;height:9px;border-radius:50%;background:#8fffe0;box-shadow:0 0 18px #5bffcf;top:18px;left:30px;}}
.hero-orbit:after{{top:auto;left:auto;right:25px;bottom:30px;background:#c4a7ff;box-shadow:0 0 18px #b58cff;}}
@keyframes masarFloat{{0%,100%{{transform:translateY(0) rotateY(-8deg)}}50%{{transform:translateY(-13px) rotateY(8deg)}}}}@keyframes masarOrbit{{to{{transform:rotateX(68deg) rotateZ(338deg)}}}}
.hero h1{{text-shadow:0 5px 30px #0005;}}.hero p{{color:#e7dff3;}}
.panel,.metric,.scholarship{{background:linear-gradient(145deg,#ffffff14,#ffffff07);border:1px solid #ffffff22;border-radius:23px;box-shadow:0 15px 45px #05030b55,inset 0 1px #ffffff12;backdrop-filter:blur(18px);color:#f4f0fb;}}
.panel p{{color:#c9bfd7;}}.metric{{transition:transform .25s ease,box-shadow .25s ease,border-color .25s ease;}}.metric:hover,.scholarship:hover{{transform:translateY(-5px);border-color:#a78bfa77;box-shadow:0 22px 55px #05030b80,0 0 28px #8b5cf622;}}
.metric b{{color:#aef8df;text-shadow:0 0 22px #3ce1b044;}}.metric span{{color:#c6bbd4;}}
.kicker,.section-kicker{{color:#bda7e8;}}.pill{{background:#143e35;color:#8af0ce;border:1px solid #4be0b333;}}.score-chip{{background:#332449;color:#d8c4ff;border:1px solid #b99aff33;}}
.note{{background:linear-gradient(100deg,#2a1d3d,#143a34);border:1px solid #ffffff22;color:#e6dff0;box-shadow:0 10px 30px #0003;}}
.road-wrap{{background:linear-gradient(135deg,#20172f,#12332e);border:1px solid #ffffff20;box-shadow:0 18px 45px #0004;}}
.station-card{{background:linear-gradient(145deg,#ffffff14,#ffffff07);border:1px solid #ffffff22;}}.station-card.complete{{border-color:#45e0b166;background:linear-gradient(145deg,#17483d99,#ffffff08);}}.station-card.active{{border:1px solid #b99aff;box-shadow:0 0 0 1px #b99aff44,0 12px 35px #0005;}}
.station-num{{background:#3b2b52;color:#d8c4ff;}}.progress-ring{{background:conic-gradient(#45e0b1 var(--progress),#3a3047 0);box-shadow:0 0 32px #45e0b122;}}.progress-ring:before{{background:#1b1427;}}.progress-ring strong{{color:#aef8df;}}
div.stButton>button,div.stDownloadButton>button{{border:1px solid #ffffff28;background:linear-gradient(145deg,#ffffff18,#ffffff08);color:#f6f0ff;box-shadow:0 7px 20px #0003,inset 0 1px #ffffff15;}}div.stButton>button:hover,div.stDownloadButton>button:hover{{border-color:#a78bfa;transform:translateY(-2px);box-shadow:0 12px 28px #0005,0 0 20px #a78bfa22;}}div.stButton>button[kind="primary"]{{background:linear-gradient(110deg,#7651b6,#9369d4 48%,#168c70);border:1px solid #ffffff35;box-shadow:0 10px 28px #754cb655,inset 0 1px #ffffff35;}}
[data-testid="stMetric"]{{background:linear-gradient(145deg,#ffffff14,#ffffff07);border:1px solid #ffffff22;color:#f4f0fb;}}[data-testid="stChatMessage"]{{border:1px solid #ffffff22;background:linear-gradient(145deg,#ffffff14,#ffffff08);color:#f4f0fb;}}
input,textarea,[data-baseweb="select"]>div{{background-color:#21182f!important;color:#f5efff!important;border-color:#ffffff28!important;}}[data-testid="stMarkdownContainer"]{{color:#eee7f7;}}[data-testid="stCaptionContainer"]{{color:#b8adc9!important;}}hr{{border-color:#ffffff1e;}}
@media(max-width:760px){{.hero-layout{{grid-template-columns:1fr;}}.hero-art{{min-height:165px;}}.hero-art svg{{max-width:245px;}}.hero{{padding:27px 22px;border-radius:23px;}}}}
@media(prefers-reduced-motion:reduce){{*,*::before,*::after{{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;}}}}
*:focus-visible{{outline:3px solid #45e0b1!important;outline-offset:3px!important;}}
</style>
""", unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def get_catalog():
    return load_scholarships(DATA_PATH)

try:
    catalog = get_catalog()
except Exception as exc:
    st.error(f"Catalog load failed: {exc}")
    st.stop()

required_cols = {"scholarship_id", "scholarship_name", "country", "university", "study_level", "eligible_degrees", "eligible_majors"}
missing_cols = required_cols - set(catalog.columns)
if missing_cols:
    st.error("Missing required catalog columns: " + ", ".join(sorted(missing_cols)))
    st.stop()

# Explicitly label every current record as demo data; no synthetic URL is
# represented as an official application destination.
if "verification_status" not in catalog:
    catalog["verification_status"] = "Demo"
if "source" not in catalog:
    catalog["source"] = "MASAR synthetic demo dataset"
if "last_updated" not in catalog:
    catalog["last_updated"] = None

records = catalog.to_dict(orient="records")
profile = st.session_state.profile or None
if profile:
    similarities = similarity_scores(profile, records)
    matches = []
    for item, sim in zip(records, similarities):
        check = evaluate(profile, item)
        preferred = profile.get("target_country", "Any") in ("Any", item.get("country"))
        matches.append({**item, **check, "ai_similarity": sim, "country_preference": preferred})
    order = {"Eligible": 0, "Needs Information": 1, "Not Eligible": 2}
    matches.sort(key=lambda x: (order[x["status"]], not x["country_preference"], -x["rule_score"], -x["ai_similarity"]))
else:
    matches = []

def pct_profile(p):
    return profile_completion_score(p)

def money_or_unknown(value):
    return value if value not in (None, "", "nan") else tr("unknown")

def get_by_id(sid):
    return next((x for x in records if str(x.get("scholarship_id")) == str(sid)), None)

def status_label(status):
    mapping = {
        "Eligible": "مستوفٍ مبدئياً" if rtl else "Potentially eligible",
        "Needs Information": "تحتاج معلومات" if rtl else "Needs information",
        "Not Eligible": "غير مستوفٍ" if rtl else "Not eligible",
    }
    return mapping.get(status, status)

def localize_reason(reason):
    if rtl:
        return reason
    replacements = {
        "المؤهل الدراسي غير محدد": "Current qualification is missing",
        "المؤهلات المقبولة غير موضحة في بيانات المنحة": "Accepted qualifications are not specified in this scholarship record",
        "المنحة لا تقيّد المؤهل وفق البيانات المسجلة": "The recorded data does not restrict the current qualification",
        "المؤهل الدراسي متوافق": "Current qualification matches the recorded requirement",
        "المرحلة الدراسية المطلوبة غير محددة": "Target study level is missing",
        "المرحلة الدراسية للمنحة غير موضحة": "Scholarship study level is not specified",
        "المرحلة الدراسية متوافقة": "Target study level matches",
        "التخصص غير محدد": "Major is missing",
        "التخصصات المقبولة غير موضحة في بيانات المنحة": "Accepted majors are not specified in this scholarship record",
        "المنحة تقبل جميع التخصصات بحسب البيانات المسجلة": "The recorded data indicates that all majors are accepted",
        "التخصص متوافق أو قريب من أحد التخصصات المقبولة": "Major matches or is closely related to a listed field",
        "المعدل يحقق الحد الأدنى المسجل على المقياس نفسه": "The academic average meets the recorded minimum on the same basis",
        "المعدل أو الحد الأدنى المطلوب غير متوفر بصيغة قابلة للتحقق": "GPA or required minimum is unavailable in a verifiable numeric format",
        "مقياس الحد الأدنى للمعدل غير موضح في بيانات المنحة": "The GPA basis for the scholarship minimum is not specified",
        "لا يوجد اختبار لغة محدد في بيانات المنحة": "No language test is specified in the scholarship record",
        "متطلب اللغة مستوفى وفق الدرجة المسجلة": "Language requirement is met according to the recorded score",
        "نوع اختبار اللغة موجود لكن الحد الأدنى للدرجة غير موضح": "A language test is listed, but its minimum score is not specified",
        "درجة اختبار اللغة غير صالحة": "Language test score is invalid",
        "درجة اختبار اللغة أو الحد الأدنى غير صالح": "Language test score or minimum is invalid",
    }
    for ar, en in replacements.items():
        if reason == ar:
            return en
    patterns = [
        ("المؤهل الحالي (", "Current qualification ("),
        (") غير مدرج ضمن المؤهلات المقبولة", ") is not among the accepted qualifications"),
        ("المرحلة الدراسية المطلوبة غير متوافقة", "Target study level does not match"),
        ("التخصص (", "Major ("),
        (") لا يطابق التخصصات المسجلة للمنحة", ") does not match the majors listed for this scholarship"),
        ("المعدل (", "GPA ("),
        (") أقل من الحد الأدنى (", ") is below the required minimum ("),
        ("معدل الطالب مسجل على مقياس ", "Student average is recorded on a "),
        (" والحد الأدنى للمنحة على مقياس ", " basis, while the scholarship minimum uses "),
        ("؛ لا يمكن المقارنة بدقة دون معيار تحويل موثوق من الجهة المانحة", "; an accurate comparison requires a conversion standard confirmed by the provider"),
        ("نتيجة اختبار ", "Result for test "),
        (" غير متوفرة", " is not available"),
        ("الاختبار المطلوب ", "Required test is "),
        (" بينما المسجل ", " while the profile lists "),
        ("درجة ", "Score for "),
        (" أقل من الحد الأدنى (", " is below the minimum ("),
    ]
    translated = reason
    for old, new in patterns:
        translated = translated.replace(old, new)
    return translated

def scholarship_card(item, match=None):
    sid = str(item.get("scholarship_id"))
    saved = sid in st.session_state.saved_ids
    st.markdown('<div class="scholarship">', unsafe_allow_html=True)
    top1, top2 = st.columns([4, 1])
    with top1:
        display_name = item.get("scholarship_name_ar") if rtl else item.get("scholarship_name")
        st.markdown(f"### {html.escape(str(display_name or item.get('scholarship_name') or tr('unknown')))}")
        st.caption(f"{item.get('university') or tr('unknown')} · {item.get('country') or tr('unknown')} · {item.get('study_level') or tr('unknown')}")
    with top2:
        safe_status = html.escape(str(item.get('verification_status', 'Demo')))
        st.markdown(f"<span class='pill'>{safe_status}</span>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.caption(("التمويل" if rtl else "Funding")); c1.write(money_or_unknown(item.get("funding_type")))
    c2.caption(tr("deadline")); c2.write(money_or_unknown(item.get("deadline")))
    c3.caption(tr("major_filter")); c3.write(", ".join(item.get("eligible_majors_ar") if rtl else item.get("eligible_majors") or [])[:90] or tr("unknown"))
    if match:
        st.write(f"**{status_label(match['status'])}** · {tr('passed')}: {match['checks_passed']}")
        st.markdown(f"<span class='score-chip'>{tr('match_score')}: {match['ai_similarity']}%</span>", unsafe_allow_html=True)
    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button(tr("unsave") if saved else tr("save"), key=f"save_{sid}", use_container_width=True):
            if saved:
                st.session_state.saved_ids.remove(sid)
                st.toast("تمت إزالة المنحة من المحفوظات." if rtl else "Scholarship removed from saved items.", icon="🗂️")
            else:
                st.session_state.saved_ids.append(sid)
                shown_name = item.get("scholarship_name_ar") if rtl else item.get("scholarship_name")
                add_masar_notification(
                    f"saved-scholarship:{sid}",
                    "تم حفظ المنحة", f"أضفت {shown_name or sid} إلى قائمتك المحفوظة. يمكنك الرجوع إليها لاحقًا.",
                    "Scholarship saved", f"{shown_name or sid} was added to your saved list. You can return to it later.", "🔖",
                )
            st.rerun()
    with b2:
        if st.button(tr("details"), key=f"detail_{sid}", use_container_width=True):
            st.session_state.selected_id = sid
            st.session_state.journey_scholarship_id = sid
            st.session_state.journey_return_station = None
            request_navigation(4)
    with b3:
        if st.button(tr("add_compare"), key=f"compare_{sid}", use_container_width=True):
            if sid not in st.session_state.compare_ids:
                st.session_state.compare_ids.append(sid)
            st.toast("Added to comparison" if not rtl else "أُضيفت للمقارنة")
            if len(st.session_state.compare_ids) >= 2:
                compare_signature = "-".join(sorted(st.session_state.compare_ids))
                add_masar_notification(
                    f"comparison-ready:{compare_signature}",
                    "أصبحت المقارنة جاهزة", "أضفت فرصتين أو أكثر. قارن التمويل والشروط والمواعيد قبل اتخاذ قرارك.",
                    "Your comparison is ready", "You added two or more options. Compare funding, requirements and deadlines before deciding.", "⚖️",
                )
    st.markdown('</div>', unsafe_allow_html=True)

def render_details(item):
    return_station = st.session_state.get("journey_return_station")
    if return_station in (3, 4):
        return_label = "Return to journey checklist" if not rtl else "العودة إلى قائمة مهام الرحلة"
        if st.button(return_label, key="return_to_journey", use_container_width=False):
            st.session_state.journey_station = int(return_station)
            st.session_state.journey_return_station = None
            request_navigation(5)
    detail_name = item.get("scholarship_name_ar") if rtl else item.get("scholarship_name")
    st.title(str(detail_name or item.get('scholarship_name') or tr('unknown')))
    st.caption(f"{item.get('university')} · {item.get('country')} · {item.get('study_level')}")
    if str(item.get("verification_status", "Demo")).lower() in ("demo", "unverified", "غير متحقق"):
        st.warning(tr("not_demo"))
    cols = st.columns(3)
    cols[0].metric(tr("funding"), money_or_unknown(item.get("funding_type")))
    cols[1].metric(tr("deadline"), money_or_unknown(item.get("deadline")))
    cols[2].metric(tr("verification"), item.get("verification_status", "Demo"))
    st.markdown(f"### {tr('overview')}")
    st.write(money_or_unknown(item.get("description_ar") if rtl else item.get("description")))
    if item.get("category_ar"):
        st.caption(("مجال المنحة: " + str(item.get("category_ar"))) if rtl else ("Category: " + str(item.get("category_en") or item.get("category_ar"))))
    st.markdown(f"### {tr('requirements')}")
    rows = [
        (term("Eligible degrees", "المؤهلات المقبولة"), item.get("eligible_degrees")),
        (term("Eligible majors", "التخصصات المقبولة"), item.get("eligible_majors_ar") if rtl else item.get("eligible_majors")),
        (term("Minimum academic average", "الحد الأدنى للمعدل الدراسي"), item.get("min_gpa")),
        (term("Recorded basis for this minimum", "المقياس المسجل لهذا الحد"), item.get("gpa_scale")),
        (term("Language test", "اختبار اللغة"), item.get("english_test")),
        (term("Minimum language score", "الحد الأدنى لدرجة اللغة"), item.get("min_english_score")),
    ]
    for label, val in rows:
        st.write(f"**{label}:** {', '.join(map(str,val)) if isinstance(val,list) else money_or_unknown(val)}")
    st.markdown(f"### {tr('funding_details')}")
    for label, key in [(term("Tuition coverage", "تغطية الرسوم الدراسية"), "tuition_coverage"), (term("Living allowance", "بدل المعيشة"), "living_allowance"), (term("Application fee", "رسوم التقديم"), "application_fee"), (term("Duration (years)", "المدة (بالسنوات)"), "duration_years")]:
        st.write(f"**{label}:** {money_or_unknown(item.get(key))}")
    st.markdown(f"### {tr('documents')}")
    docs = item.get("required_documents") or []
    st.write(", ".join(map(str, docs)) if docs else tr("unknown"))
    # Reaching the document list from the document-preparation station is a
    # verifiable action, so complete that specific task automatically.
    if return_station == 3:
        mark_journey_task(str(item.get("scholarship_id")), 6, True)
    st.markdown(f"### {tr('source')} & {tr('updated')}")
    st.write(f"{money_or_unknown(item.get('source'))} · {money_or_unknown(item.get('last_updated'))}")
    url = item.get("application_url")
    if is_verified_https_url(url, item.get("verification_status", "Demo")):
        st.markdown(f"[{tr('official')}]({url})")
    else:
        st.info("No verified official application URL is available for this demo record." if not rtl else "لا يتوفر رابط تقديم رسمي متحقق لهذا السجل التجريبي.")
    if profile:
        match = next((x for x in matches if str(x["scholarship_id"]) == str(item["scholarship_id"])), None)
        if match:
            st.markdown(f"### {tr('why')}")
            mark_journey_task(str(item.get("scholarship_id")), 3, True)
            st.write(f"**{status_label(match['status'])}**")
            for title, arr in [(tr("passed"), match["reasons"]), (tr("failed"), match["failed"]), (tr("missing"), match["missing"])]:
                if arr:
                    st.markdown(f"**{title}**")
                    for reason in arr: st.write("• " + localize_reason(reason))

def profile_wizard():
    steps = [tr("personal"), tr("education"), tr("field"), tr("grades"), tr("language"), tr("review")]
    p = st.session_state.profile
    idx = int(st.session_state.profile_step)
    st.markdown(f"### {tr('profile')} · {tr('step')} {idx+1}/6")
    st.caption(" · ".join(steps))
    st.progress((idx + 1) / 6)
    st.caption(tr("profile_intro"))
    st.caption("يمكنك الرجوع لأي خطوة وتعديلها، وسيتم الاحتفاظ بما أدخلته." if rtl else "You can return to any step and edit it. Your entries are kept as you move around.")

    # Initialize stable widget keys from the saved profile only once. Values
    # are then written back on every widget change via persist_profile_step_state.
    widget_defaults = {
        "_profile_full_name": p.get("full_name", ""),
        "_profile_target_country": p.get("target_country", "Any"),
        "_profile_degree_level": p.get("degree_level", "Bachelor"),
        "_profile_preferred_study_level": p.get("preferred_study_level", "Master"),
        "_profile_major": p.get("major", ""),
        "_profile_interests": p.get("interests", ""),
        "_profile_gpa": float(p.get("gpa")) if p.get("gpa") not in (None, "") else None,
        "_profile_english_level": p.get("english_level", "Intermediate"),
        "_profile_english_test": p.get("english_test", ""),
        "_profile_english_score": float(p.get("english_score")) if p.get("english_score") not in (None, "") else None,
    }
    for widget_key, default_value in widget_defaults.items():
        if widget_key not in st.session_state:
            st.session_state[widget_key] = default_value

    if idx == 3 and p.get("gpa_needs_update"):
        st.warning(
            "أعد إدخال المعدل على أساس 100؛ لم نُحوّل القيمة القديمة حتى لا تتغير دلالتها."
            if rtl else
            "Please re-enter your average on a 100-point basis. The previous value was not converted, to avoid changing its meaning."
        )

    name = country = current = target = major = interests = None
    gpa = english = test = score = None
    country_options = ["Any"] + sorted(catalog.country.dropna().astype(str).unique().tolist())
    degrees = ["High School", "Diploma", "Bachelor", "Master", "PhD"]
    targets = ["Bachelor", "Master", "PhD"]
    levels = ["Beginner", "Intermediate", "Advanced"]
    tests = ["", "IELTS", "TOEFL", "Duolingo English Test", "Other"]

    if idx == 0:
        name = st.text_input(
            tr("full_name"), key="_profile_full_name", on_change=persist_profile_step_state,
            placeholder="مثال: أحمد محمد" if rtl else "Example: Alex Morgan",
            help="اكتب الاسم الذي ترغب في ظهوره في ملفك." if rtl else "Enter the name you want shown on your profile.",
        )
        st.caption("مطلوب · اكتب اسمك كما تريد ظهوره في ملفك." if rtl else "Required · Enter the name you want shown on your profile.")
        country = st.selectbox(
            tr("target_country"), country_options, key="_profile_target_country",
            on_change=persist_profile_step_state,
            help="اختياري · اتركه على الكل إن لم تكن قد حددت دولة." if rtl else "Optional · Keep Any if you have not chosen a country yet.",
        )
        st.caption("اختياري · اختر الدولة التي تفضّل الدراسة فيها، أو اتركها على الكل." if rtl else "Optional · Choose a preferred study destination, or leave it set to Any.")
    elif idx == 1:
        current = st.selectbox(tr("current_degree"), degrees, key="_profile_degree_level", on_change=persist_profile_step_state)
        st.caption("مطلوب · اختر آخر مؤهل دراسي حصلت عليه أو تدرسه حاليًا." if rtl else "Required · Choose your latest completed or current qualification.")
        target = st.selectbox(tr("target_degree"), targets, key="_profile_preferred_study_level", on_change=persist_profile_step_state)
        st.caption("مطلوب · حدّد المرحلة التي تريد الحصول على منحة لدراستها." if rtl else "Required · Select the degree level you want a scholarship for.")
    elif idx == 2:
        major = st.text_input(
            tr("major"), key="_profile_major", on_change=persist_profile_step_state,
            placeholder="مثال: الذكاء الاصطناعي" if rtl else "Example: Artificial Intelligence",
            help="اكتب اسم التخصص كما يظهر في سجلك الدراسي." if rtl else "Enter the major exactly as it appears in your academic record.",
        )
        st.caption("مطلوب · اكتب اسم تخصصك كما يظهر في سجلك الدراسي." if rtl else "Required · Enter your major as it appears in your academic record.")
        interests = st.text_area(
            tr("interests"), key="_profile_interests", on_change=persist_profile_step_state,
            placeholder="مثال: تعلم الآلة، تحليل البيانات" if rtl else "Example: Machine learning, data analysis",
            help="اختياري · يساعد في ترتيب النتائج الأقرب لاهتماماتك." if rtl else "Optional · Helps rank opportunities close to your interests.",
        )
        st.caption("اختياري · أضف مجالات تهمك لمساعدة مسار في ترتيب الفرص الأقرب لاهتماماتك." if rtl else "Optional · Add areas of interest to help rank relevant opportunities.")
    elif idx == 3:
        gpa = st.number_input(
            "المعدل الدراسي" if rtl else "Academic average",
            min_value=0.0, max_value=100.0, value=None,
            placeholder="مثال: 95" if rtl else "Example: 95",
            step=0.1, format="%.2f", key="_profile_gpa",
            on_change=persist_profile_step_state,
            help="أدخل معدلك كما يظهر في كشف الدرجات، من 100. مثال: 95 أو 87.5." if rtl else "Enter your average as shown on your transcript, out of 100. Example: 95 or 87.5.",
        )
        st.caption(
            "أدخل معدلك كما يظهر في كشف الدرجات، من 100. مثال: 95. يمكنك إدخال رقم عشري مثل 87.5."
            if rtl else
            "Enter your average as shown on your transcript, out of 100. Example: 95. Decimal values such as 87.5 are accepted."
        )
        st.caption("مطلوب · أدخل قيمة من 0 إلى 100، ولا تحتاج إلى اختيار مقياس." if rtl else "Required · Enter a value from 0 to 100. No grading-scale selection is needed.")
    elif idx == 4:
        english = st.selectbox(tr("english_level"), levels, key="_profile_english_level", on_change=persist_profile_step_state)
        st.caption("مطلوب · اختر المستوى الأقرب لقدرتك الحالية في اللغة الإنجليزية." if rtl else "Required · Choose the level closest to your current English ability.")
        test = st.selectbox(
            tr("test"), tests, key="_profile_english_test", on_change=persist_profile_step_state,
            format_func=lambda value: ("لا يوجد / لم أختبر بعد" if rtl else "Not taken / Not applicable") if value == "" else value,
        )
        st.caption("اختياري · اختر اختبارًا فقط إذا كنت قد حصلت على نتيجته." if rtl else "Optional · Select a test only if you already have a result.")
        if test:
            score_max = {"IELTS": 9.0, "TOEFL": 120.0, "Duolingo English Test": 160.0}.get(test, 1000.0)
            # Clamp only the displayed input to the chosen test's range; final
            # validation still checks the value and never converts test scores.
            saved_language_score = st.session_state.get("_profile_english_score")
            if saved_language_score not in (None, "") and float(saved_language_score) > score_max:
                st.session_state["_profile_english_score"] = score_max
            score = st.number_input(
                tr("score"), min_value=0.0, max_value=score_max, value=None,
                placeholder="أدخل الدرجة" if rtl else "Enter score",
                step=0.5, key="_profile_english_score", on_change=persist_profile_step_state,
                help="أدخل الدرجة كما تظهر في نتيجة الاختبار." if rtl else "Enter the score exactly as shown on your test result.",
            )
            st.caption("أدخل الدرجة كما تظهر في نتيجة الاختبار." if rtl else "Enter the score exactly as shown on your test result.")
        else:
            score = 0.0
            st.caption("يمكنك تجاوز بيانات الاختبار إذا لم تختبر بعد." if rtl else "You can skip test details if you have not taken a test.")
    else:
        persist_profile_step_state()
        p = st.session_state.profile
        st.markdown("#### " + ("راجع بياناتك قبل الحفظ" if rtl else "Review your details before saving"))
        st.write(f"**{tr('full_name')}:** {p.get('full_name','—')}")
        st.write(f"**{tr('target_country')}:** {p.get('target_country','Any')}")
        st.write(f"**{tr('current_degree')}:** {p.get('degree_level','—')} → {p.get('preferred_study_level','—')}")
        st.write(f"**{tr('major')}:** {p.get('major','—')}")
        st.write(f"**{tr('gpa')}:** {p.get('gpa','—')} / 100")
        st.write(f"**{tr('test')}:** {p.get('english_test') or '—'} {p.get('english_score') or ''}")
        st.info(
            "بعد الحفظ، يفحص مسار الشروط المعروفة لكل منحة، ثم يرتّب النتائج حسب مدى الصلة. ستظهر لك النتائج مع توضيح الشروط المستوفاة والمعلومات التي تحتاج إلى تحقق."
            if rtl else
            "After saving, MASAR checks each scholarship's recorded requirements, then ranks relevant results. You will see the results with passed requirements and items that still need verification."
        )

    # Save the visible step before either navigation action. The same helper is
    # also called by field callbacks and before browser/sidebar navigation.
    persist_profile_step_state()
    left, right = st.columns(2)
    with left:
        back_clicked = st.button("السابق" if rtl else "Previous", key=f"profile_prev_{idx}", disabled=idx == 0, use_container_width=True)
    with right:
        forward_label = tr("save_profile") if idx == 5 else tr("next")
        forward_clicked = st.button(forward_label, key=f"profile_next_{idx}", type="primary", use_container_width=True)

    if back_clicked:
        st.session_state.profile_step = max(0, idx - 1)
        st.rerun()

    if forward_clicked:
        p = st.session_state.profile
        if idx == 0 and not str(p.get("full_name", "")).strip():
            st.error("الاسم مطلوب. أدخل اسمك للمتابعة." if rtl else "Name is required. Enter your name to continue.")
            return
        if idx == 2 and not str(p.get("major", "")).strip():
            st.error("التخصص مطلوب. أدخل تخصصك للمتابعة." if rtl else "Major is required. Enter your major to continue.")
            return
        if idx == 3:
            grade_errors = validate_student({**p, "full_name": p.get("full_name") or "Student", "major": p.get("major") or "Undeclared"})
            grade_errors = [error for error in grade_errors if "المعدل الدراسي" in error or "المعدل" in error]
            if grade_errors:
                for error in grade_errors:
                    st.error(error if rtl else "Enter a valid academic average from 0 to 100, such as 95 or 87.5.")
                return
        if idx == 4:
            language_errors = validate_student({**p, "full_name": p.get("full_name") or "Student", "major": p.get("major") or "Undeclared"})
            language_errors = [e for e in language_errors if "درجة اختبار اللغة" in e or "درجة IELTS" in e or "درجة TOEFL" in e or "درجة Duolingo" in e]
            if language_errors:
                for error in language_errors:
                    st.error(error if rtl else "Check the language-test score and enter a value within the test's stated range.")
                return
        if idx == 5:
            validation_errors = validate_student(p)
            if validation_errors:
                for error in validation_errors:
                    st.error(error if rtl else {
                        "اسم الطالب مطلوب.": "Full name is required.",
                        "التخصص مطلوب.": "Major is required.",
                        "أدخل المعدل الدراسي كرقم، مثل 95 أو 87.5.": "Enter a numeric academic average, such as 95 or 87.5.",
                        "المعدل الدراسي يجب أن يكون بين 0 و100.": "The academic average must be between 0 and 100.",
                    }.get(error, error))
                return
            st.session_state.profile = p
            st.session_state.profile_step = 0
            st.session_state.profile_saved_notice = True
            profile_id = profile_fingerprint(p)
            add_masar_notification(
                f"profile-saved:{profile_id}",
                "تم حفظ ملفك بنجاح", "أصبح ملفك جاهزًا للتحليل. راجع المنح المقترحة وتحقق من شروط كل فرصة.",
                "Profile saved successfully", "Your profile is ready for analysis. Review suggested scholarships and verify each opportunity's requirements.", "✅",
            )
            request_navigation(3)
            return
        st.session_state.profile_step = min(5, idx + 1)
        st.rerun()

def sync_journey_task(scholarship_id, task_id):
    widget_key = f"journey_{scholarship_id}_{task_id}"
    mark_journey_task(scholarship_id, task_id, bool(st.session_state.get(widget_key, False)))

def workspace_payload():
    return build_workspace(
        profile=st.session_state.profile,
        saved_ids=st.session_state.saved_ids,
        compare_ids=st.session_state.compare_ids,
        journey_done=st.session_state.journey_done,
        application_status=st.session_state.application_status,
        journey_scholarship_id=st.session_state.journey_scholarship_id,
        chat=st.session_state.chat,
        notifications=st.session_state.notifications,
        notification_event_keys=st.session_state.notification_event_keys,
    )

def restore_workspace(raw_bytes):
    """Restore a size-limited, versioned and allow-listed JSON workspace."""
    valid_ids = {str(row.get("scholarship_id")) for row in records}
    restored = sanitize_workspace(raw_bytes, valid_ids)
    if restored is None:
        return False
    for key, value in restored.items():
        st.session_state[key] = value
    st.session_state.profile_step = 0
    return True

# Sidebar and language control
with st.sidebar:
    st.markdown("<div style='padding:12px 8px 6px'><div style='font-size:23px;font-weight:850;letter-spacing:-.8px'>MASAR<span style='color:#69d5b4'>.</span></div><div style='font-size:10px;letter-spacing:1.5px;color:#c9bdd8;font-weight:700'>SCHOLARSHIP INTELLIGENCE</div></div>", unsafe_allow_html=True)
    st.caption("✦ " + ("مساعدك الذكي" if rtl else "Your intelligent companion"))
    language = st.selectbox("Language / اللغة", ["العربية", "English"], index=0 if rtl else 1)
    new_lang = "ar" if language == "العربية" else "en"
    if new_lang != st.session_state.lang:
        st.session_state.lang = new_lang
        st.session_state.pending_nav_index = 0
        st.session_state.page_history = []
        st.session_state.nav_page = TEXT[new_lang]["nav"][0]
        try:
            st.query_params["page"] = "0"
        except Exception:
            pass
        st.rerun()
    st.divider()
    # Synchronize the sidebar, in-app history, and browser URL before creating
    # the keyed radio widget. Missing ?page= means the home page (including a
    # browser Back action from the first internal route).
    nav_names = tr("nav")
    pending_index = st.session_state.pop("pending_nav_index", None)
    active_index = st.session_state.get("active_page_index")
    raw_url_page = st.query_params.get("page") if hasattr(st, "query_params") else None
    try:
        url_index = int(raw_url_page) if raw_url_page is not None else 0
    except (TypeError, ValueError):
        url_index = 0
    if not 0 <= url_index < len(nav_names):
        url_index = 0

    browser_history_navigation = False
    if pending_index is not None:
        try:
            pending_index = int(pending_index)
        except (TypeError, ValueError):
            pending_index = None
        if pending_index is not None and 0 <= pending_index < len(nav_names):
            st.session_state.nav_page = nav_names[pending_index]
    elif active_index is not None and url_index != active_index:
        # The URL changed without an app-generated pending route: browser
        # Back/Forward was used. Restore that page and align the app stack.
        browser_history_navigation = True
        st.session_state.nav_page = nav_names[url_index]
        history = list(st.session_state.get("page_history", []))
        if url_index in history:
            history = history[:history.index(url_index)]
        elif history and history[-1] != active_index:
            history.append(active_index)
        elif not history:
            history.append(active_index)
        st.session_state.page_history = history[-30:]
    elif active_index is None:
        st.session_state.nav_page = nav_names[url_index]

    if st.session_state.nav_page not in nav_names:
        st.session_state.nav_page = nav_names[0]
    page = st.radio("Navigate" if not rtl else "التنقل", nav_names, key="nav_page", on_change=preserve_current_page_inputs, label_visibility="collapsed")
    new_index = nav_names.index(page)
    if active_index is not None and new_index != active_index and pending_index is None and not browser_history_navigation:
        history = list(st.session_state.get("page_history", []))
        if not history or history[-1] != active_index:
            history.append(active_index)
        st.session_state.page_history = history[-30:]
    st.session_state.active_page_index = new_index
    try:
        if str(st.query_params.get("page", "")) != str(new_index):
            st.query_params["page"] = str(new_index)
    except Exception:
        pass
    st.divider()
    unread = unread_count(st.session_state.notifications)
    notif_button_label = f"🔔 {tr('notifications')} · {unread}" if unread else f"🔔 {tr('notifications')}"
    with st.popover(notif_button_label, use_container_width=True):
        st.markdown(f"### {tr('notification_center')}")
        st.caption(f"{unread} {tr('unread')}" if unread else tr("no_notifications"))
        if st.session_state.notifications:
            for notice in reversed(st.session_state.notifications[-20:]):
                notice_title = notice.get("title_ar") if rtl else notice.get("title_en")
                notice_body = notice.get("body_ar") if rtl else notice.get("body_en")
                notice_icon = html.escape(str(notice.get("icon", "✨")))
                notice_title = html.escape(str(notice_title or ""))
                notice_body = html.escape(str(notice_body or ""))
                notice_time = html.escape(str(notice.get("created_at", "")))
                notice_opacity = "1" if not notice.get("read", False) else ".68"
                st.markdown(
                    f"<div style='padding:11px 12px;margin:8px 0;border:1px solid #ffffff24;border-radius:13px;background:#ffffff0b;opacity:{notice_opacity}'>"
                    f"<div style='font-weight:750'>{notice_icon} {notice_title}</div>"
                    f"<div style='font-size:12px;line-height:1.7;margin-top:4px'>{notice_body}</div>"
                    f"<div style='font-size:10px;color:#c9bfd8;margin-top:6px'>{notice_time}</div></div>",
                    unsafe_allow_html=True,
                )
            notif_col1, notif_col2 = st.columns(2)
            with notif_col1:
                if unread and st.button(tr("mark_read"), key="masar_mark_notifications_read", use_container_width=True):
                    st.session_state.notifications = mark_all_read(st.session_state.notifications)
                    st.rerun()
            with notif_col2:
                if st.button(tr("clear_notifications"), key="masar_clear_notifications", use_container_width=True):
                    st.session_state.notifications = []
                    st.rerun()
        else:
            st.info(tr("no_notifications"))
    provider_label = "● المساعد المعرفي المحلي جاهز · بدون API" if rtl else "● Local knowledge assistant ready · No API"
    st.markdown("<div style='padding:10px 12px;border:1px solid #ffffff20;border-radius:13px;background:#ffffff0c;font-size:12px'>" + provider_label + "</div>", unsafe_allow_html=True)
    st.caption(f"{len(catalog)} {'سجلاً تجريبياً' if rtl else 'demo records'}")
    st.caption(term("No live provider verification", "لا يوجد تحقق مباشر من الجهات المانحة"))
    st.caption(tr("not_auth"))
    st.divider()
    st.caption(tr("backup_help"))
    st.download_button(tr("backup"), json.dumps(workspace_payload(), ensure_ascii=False, indent=2),
                       file_name="masar_workspace_backup.json", mime="application/json", use_container_width=True)
    uploaded_backup = st.file_uploader(tr("restore"), type=["json"], key="workspace_restore_upload")
    if uploaded_backup is not None:
        digest = hashlib.sha256(uploaded_backup.getvalue()).hexdigest()
        if st.session_state.get("restored_backup_digest") != digest:
            if restore_workspace(uploaded_backup.getvalue()):
                st.session_state.restored_backup_digest = digest
                st.success(tr("restore_success"))
                st.rerun()
            else:
                st.error(tr("restore_error"))

# A compact page-level Back action is available only when the student has
# actually visited another in-app page. The browser's own Back/Forward is also
# synchronized through the page query parameter above.
_page_history = list(st.session_state.get("page_history", []))
if _page_history:
    back_label = "→ رجوع" if rtl else "← Back"
    if st.button(back_label, key="masar_page_back", use_container_width=False):
        target_page = _page_history.pop()
        st.session_state.page_history = _page_history
        request_navigation(target_page, remember=False)

# RTL/LTR is set at the page level; individual controls remain native Streamlit.
if rtl:
    st.markdown("<style>.block-container{text-align:right;} [data-testid='stMarkdownContainer']{direction:rtl;} .stSelectbox,.stTextInput,.stTextArea{direction:rtl;}</style>", unsafe_allow_html=True)

if page == tr("nav")[0]:
    hero_dir = "rtl" if rtl else "ltr"
    hero_art = """<div class='hero-art' aria-hidden='true'><div class='hero-orbit'></div><svg viewBox='0 0 360 280' xmlns='http://www.w3.org/2000/svg' role='presentation'><defs><radialGradient id='masarCore' cx='35%' cy='28%'><stop stop-color='#e8fff8'/><stop offset='.22' stop-color='#8cf5d5'/><stop offset='.58' stop-color='#35bda0'/><stop offset='1' stop-color='#31517b'/></radialGradient><linearGradient id='masarRing' x1='0' x2='1'><stop stop-color='#b99aff'/><stop offset='.5' stop-color='#e7dcff'/><stop offset='1' stop-color='#48f0c0'/></linearGradient><filter id='masarGlow'><feGaussianBlur stdDeviation='7' result='b'/><feMerge><feMergeNode in='b'/><feMergeNode in='SourceGraphic'/></feMerge></filter></defs><ellipse cx='180' cy='145' rx='118' ry='44' fill='none' stroke='url(#masarRing)' stroke-width='2.5' transform='rotate(-24 180 145)' opacity='.9'/><ellipse cx='180' cy='145' rx='108' ry='53' fill='none' stroke='#a78bfa' stroke-width='1.5' transform='rotate(48 180 145)' opacity='.7'/><circle cx='180' cy='137' r='66' fill='#49e3bc' opacity='.13' filter='url(#masarGlow)'/><circle cx='180' cy='137' r='53' fill='url(#masarCore)' stroke='#d5fff3' stroke-width='2' filter='url(#masarGlow)'/><path d='M148 137 Q180 91 212 137 Q180 183 148 137Z' fill='#e9fff8' opacity='.22'/><path d='M180 84V190 M127 137H233 M143 100L217 174 M217 100L143 174' stroke='#eafffa' stroke-width='1.2' opacity='.48'/><circle cx='180' cy='137' r='13' fill='#f4fffc' opacity='.9'/><circle cx='75' cy='91' r='6' fill='#b99aff' filter='url(#masarGlow)'/><circle cx='281' cy='184' r='7' fill='#69f5cc' filter='url(#masarGlow)'/><circle cx='260' cy='67' r='4' fill='#fff' filter='url(#masarGlow)'/><path d='M75 91L126 112 M233 158L281 184 M215 99L260 67' stroke='#b7fce8' stroke-width='1' stroke-dasharray='3 6' opacity='.7'/><rect x='35' y='220' width='104' height='28' rx='14' fill='#ffffff14' stroke='#ffffff45'/><text x='87' y='238' text-anchor='middle' fill='#eafff8' font-size='10' font-weight='700'>SMART MATCH</text><rect x='222' y='220' width='104' height='28' rx='14' fill='#ffffff14' stroke='#ffffff45'/><text x='274' y='238' text-anchor='middle' fill='#eafff8' font-size='10' font-weight='700'>YOUR FUTURE</text></svg></div>"""
    st.markdown(f"<section class='hero'><div class='hero-layout' dir='{hero_dir}'><div><div class='eyebrow'>✦ {tr('tag')}</div><h1>{tr('hero')}</h1><p>{tr('subhero')}</p></div>{hero_art}</div></section>", unsafe_allow_html=True)
    st.markdown(f"<div class='note'>ⓘ {tr('demo')} {tr('catalog_notice')}</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='panel' style='margin-top:18px'><div class='section-kicker'>WELCOME TO MASAR</div><h3>ابدأ رحلتك بخطوات واضحة</h3><p style='color:#c9bfd7'>تساعدك مسار على اكتشاف المنح التي تناسب مؤهلاتك واهتماماتك، وفهم شروطها قبل الانتقال إلى موقع الجهة المانحة.</p></div>"
        if rtl else
        "<div class='panel' style='margin-top:18px'><div class='section-kicker'>WELCOME TO MASAR</div><h3>Find your next opportunity, step by step</h3><p style='color:#c9bfd7'>MASAR helps you discover scholarships that fit your qualifications and interests, and understand their requirements before visiting the provider's website.</p></div>",
        unsafe_allow_html=True,
    )
    cta1, cta2 = st.columns(2)
    with cta1:
        if st.button(tr("build"), type="primary", use_container_width=True):
            request_navigation(1)
    with cta2:
        if st.button(tr("explore"), use_container_width=True):
            request_navigation(2)
    st.markdown("### " + ("كيف تستخدم مسار؟" if rtl else "How to use MASAR"))
    guide_steps = [
        ("01", "أدخل بياناتك" if rtl else "Enter your details"),
        ("02", "حدّد تخصصك ومرحلتك" if rtl else "Set your major and level"),
        ("03", "أضف معدلك وتفضيلاتك" if rtl else "Add your average and preferences"),
        ("04", "ابحث عن المنح المناسبة" if rtl else "Find matching scholarships"),
        ("05", "راجع الشروط والنتائج" if rtl else "Review requirements and results"),
    ]
    guide_cols = st.columns(5)
    for guide_col, (number, label) in zip(guide_cols, guide_steps):
        with guide_col:
            st.markdown(f"<div class='station-card' style='min-height:94px'><div class='station-num'>{number}</div><b style='font-size:13px'>{label}</b></div>", unsafe_allow_html=True)
    st.write("")
    a,b,c,d = st.columns(4)
    for col, val, label in [(a,len(catalog),tr("count")),(b,catalog.country.nunique(),tr("countries")),(c,sum(x["status"]=="Eligible" for x in matches),tr("eligible")),(d,len(st.session_state.saved_ids),tr("saved"))]:
        with col: st.markdown(f"<div class='metric'><span>{label}</span><b>{val}</b></div>", unsafe_allow_html=True)
    left,right = st.columns([1.35,1])
    with left:
        st.markdown(f"### {tr('home')}")
        st.caption(term("A focused overview of your current workspace", "ملخص واضح لحالة مساحة عملك الحالية"))
        st.markdown(f"<div class='panel'><div class='kicker'>01 · DISCOVER</div><h3>{tr('discover')}</h3><p>{'Search a demo catalog with filters for country, degree and funding.' if not rtl else 'ابحث في دليل تجريبي باستخدام الدولة والمرحلة ونوع التمويل.'}</p></div>", unsafe_allow_html=True)
        st.markdown(f"<div class='panel'><div class='kicker'>02 · UNDERSTAND</div><h3>{tr('matches')}</h3><p>{'Review eligibility evidence and missing information.' if not rtl else 'راجع شروط الأهلية والمعلومات التي تحتاج إلى تحقق.'}</p></div>", unsafe_allow_html=True)
        st.markdown(f"<div class='panel'><div class='kicker'>03 · MOVE FORWARD</div><h3>{tr('journey')}</h3><p>{'Turn your chosen opportunity into an actionable preparation plan.' if not rtl else 'حوّل الفرصة المختارة إلى خطة تحضير قابلة للمتابعة.'}</p></div>", unsafe_allow_html=True)
    with right:
        st.markdown(f"### {tr('start')}")
        if profile:
            st.success(f"{tr('welcome')}, {profile.get('full_name')} · {tr('profile_saved')}")
            completion = pct_profile(profile)
            st.markdown(f"<div style='display:flex;align-items:center;gap:18px;margin:14px 0 18px'><div class='progress-ring' style='--progress:{completion*3.6}deg'><strong>{completion}%</strong></div><div><div class='section-kicker'>{tr('completion')}</div><b>{tr('profile_saved')}</b><p style='color:#756b7d;font-size:13px'>{tr('continue_journey')}</p></div></div>", unsafe_allow_html=True)
            if completion < 100:
                st.info((f"ممتاز، أكملت {completion}% من ملفك. بقيت بعض البيانات، أكملها عندما تكون مستعدًا.") if rtl else (f"Nice progress: your profile is {completion}% complete. A few details remain; continue when you're ready."))
            else:
                st.success("ملفك مكتمل! انتقل إلى المنح المناسبة وراجع شروط كل فرصة." if rtl else "Your profile is complete! Explore your matches and review each opportunity's requirements.")
            if matches:
                st.metric(tr("eligible"), sum(x["status"] == "Eligible" for x in matches))
        else:
            st.info(tr("profile_needed"))
            st.markdown("<div class='progress-ring' style='--progress:0deg'><strong>0%</strong></div>", unsafe_allow_html=True)
        st.markdown(f"**{tr('deadline')}:**")
        dates = pd.to_datetime(catalog["deadline"], errors="coerce").dropna()
        future = dates[dates >= pd.Timestamp(date.today())]
        st.write(future.min().date().isoformat() if not future.empty else tr("no_deadline"))
        st.markdown(f"<div class='note'>{tr('not_auth')}</div>", unsafe_allow_html=True)
    st.divider()
    st.markdown("### " + ("انتقل مباشرة" if rtl else "Jump back in"))
    quick = st.columns(4)
    quick_routes = [(1, "الملف الأكاديمي" if rtl else "Profile"), (2, "اكتشاف المنح" if rtl else "Discover"), (5, "رحلتي" if rtl else "Journey"), (8, "مساعد MASAR" if rtl else "AI assistant")]
    for col, (route_index, label) in zip(quick, quick_routes):
        with col:
            if st.button(label, key=f"quick_route_{route_index}", use_container_width=True):
                request_navigation(route_index)
    if matches:
        st.divider()
        st.markdown(f"### {tr('top_matches')}")
        for recommendation in [x for x in matches if x["status"] != "Not Eligible"][:2]:
            scholarship_card(recommendation, recommendation)

elif page == tr("nav")[1]:
    st.markdown(f"## {tr('profile')}")
    profile_wizard()
    if profile:
        st.divider()
        if st.button(tr("logout_clear")):
            st.session_state.profile = {}
            st.session_state.profile_step = 0
            st.session_state.notification_event_keys = [
                key for key in st.session_state.notification_event_keys
                if not str(key).startswith("profile-progress:")
                and not str(key).startswith("profile-saved:")
                and not str(key).startswith("matches-ready:")
            ]
            st.rerun()
        st.download_button("Download profile JSON" if not rtl else "تنزيل نسخة الملف JSON", json.dumps(profile, ensure_ascii=False, indent=2), "masar_profile.json", "application/json")

elif page == tr("nav")[2]:
    st.markdown(f"## {tr('discover')}")
    st.caption("ابحث عن الفرص وضيّق النتائج حسب الدولة والمرحلة والتمويل. تبقى اختياراتك محفوظة عند الانتقال والعودة." if rtl else "Search opportunities and narrow results by country, study level and funding. Your filters stay saved when you move between pages.")
    filters = dict(st.session_state.get("discover_filters", {}))
    countries = [tr("any")] + sorted(catalog.country.dropna().astype(str).unique().tolist())
    degrees = [tr("any")] + sorted(catalog.study_level.dropna().astype(str).unique().tolist())
    funds = [tr("any")] + sorted(catalog.funding_type.dropna().astype(str).unique().tolist())
    major_pairs = sorted({(m, ma) for vals, ar_vals in zip(catalog.eligible_majors, catalog.eligible_majors_ar) for m, ma in zip((vals or []), (ar_vals or []))}, key=lambda x: x[1 if rtl else 0])
    major_labels = [tr("all_fields")] + [pair[1] if rtl else pair[0] for pair in major_pairs]
    major_lookup = {label: pair[0] for label, pair in zip(major_labels[1:], major_pairs)}
    category_col = "category_ar" if rtl else "category_en"
    categories = [tr("any")] + sorted(catalog[category_col].dropna().astype(str).unique().tolist())
    deadlines = [tr("any"), tr("upcoming"), tr("expired"), tr("undated")]
    sorts = [tr("name"), tr("soon"), tr("relevance")]
    defaults = {
        "_discover_query": filters.get("query", ""),
        "_discover_country": filters.get("country") if filters.get("country") in countries else tr("any"),
        "_discover_degree": filters.get("degree") if filters.get("degree") in degrees else tr("any"),
        "_discover_funding": filters.get("funding") if filters.get("funding") in funds else tr("any"),
        "_discover_major": filters.get("major_label") if filters.get("major_label") in major_labels else tr("all_fields"),
        "_discover_category": filters.get("category") if filters.get("category") in categories else tr("any"),
        "_discover_deadline": filters.get("deadline") if filters.get("deadline") in deadlines else tr("any"),
        "_discover_sort": filters.get("sort") if filters.get("sort") in sorts else tr("relevance"),
    }
    for widget_key, value in defaults.items():
        if widget_key not in st.session_state:
            st.session_state[widget_key] = value
    q = st.text_input(tr("search"), key="_discover_query", on_change=save_discovery_filters)
    c1,c2,c3,c4 = st.columns(4)
    with c1: country = st.selectbox(tr("country"), countries, index=countries.index(defaults["_discover_country"]), key="_discover_country", on_change=save_discovery_filters)
    with c2: degree = st.selectbox(tr("degree"), degrees, index=degrees.index(defaults["_discover_degree"]), key="_discover_degree", on_change=save_discovery_filters)
    with c3: funding = st.selectbox(tr("funding"), funds, index=funds.index(defaults["_discover_funding"]), key="_discover_funding", on_change=save_discovery_filters)
    with c4: major_label = st.selectbox(tr("major_filter"), major_labels, index=major_labels.index(defaults["_discover_major"]), key="_discover_major", on_change=save_discovery_filters)
    category = st.selectbox("مجال المنحة" if rtl else "Scholarship category", categories, index=categories.index(defaults["_discover_category"]), key="_discover_category", on_change=save_discovery_filters)
    major = major_lookup.get(major_label)
    deadline_filter = st.selectbox(tr("deadline_filter"), deadlines, index=deadlines.index(defaults["_discover_deadline"]), key="_discover_deadline", on_change=save_discovery_filters)
    sort = st.selectbox(tr("sort"), sorts, index=sorts.index(defaults["_discover_sort"]), key="_discover_sort", on_change=save_discovery_filters)
    save_discovery_filters()
    view = catalog.copy()
    if q:
        view = search_catalog(view, q)
    if country != tr("any"): view = view[view.country == country]
    if degree != tr("any"): view = view[view.study_level == degree]
    if funding != tr("any"): view = view[view.funding_type == funding]
    if major: view = view[view.eligible_majors.apply(lambda arr: major in (arr or []))]
    if category != tr("any"): view = view[view[category_col] == category]
    parsed_deadlines = pd.to_datetime(view.deadline, errors="coerce")
    today = pd.Timestamp(date.today())
    if deadline_filter == tr("upcoming"):
        view = view[parsed_deadlines >= today]
    elif deadline_filter == tr("expired"):
        view = view[parsed_deadlines < today]
    elif deadline_filter == tr("undated"):
        view = view[parsed_deadlines.isna()]
    if sort == tr("name"): view = view.sort_values("scholarship_name")
    elif sort == tr("soon"): view = view.assign(_date=pd.to_datetime(view.deadline, errors="coerce")).sort_values("_date", na_position="last").drop(columns="_date")
    elif profile:
        rank = {str(x["scholarship_id"]): i for i,x in enumerate(matches)}
        view = view.assign(_rank=view.scholarship_id.astype(str).map(rank)).sort_values("_rank").drop(columns="_rank")
    discovery_used = bool(
        q.strip()
        or country != tr("any")
        or degree != tr("any")
        or funding != tr("any")
        or major is not None
        or category != tr("any")
        or deadline_filter != tr("any")
    )
    if discovery_used and st.session_state.get("journey_scholarship_id"):
        mark_journey_task(st.session_state.journey_scholarship_id, 2, True)
    st.caption(f"{len(view)} {tr('results')}")
    if view.empty: st.info(tr("no_results"))
    else:
        lookup = {str(x["scholarship_id"]): x for x in matches}
        for item in view.to_dict(orient="records"):
            scholarship_card(item, lookup.get(str(item["scholarship_id"])))

elif page == tr("nav")[3]:
    if st.session_state.get("profile_saved_notice"):
        st.success(tr("save_profile_success"))
        st.session_state.profile_saved_notice = False
    st.markdown(f"## {tr('matches_title')}")
    st.caption(tr("explain"))
    st.info(
        "اكتمل ملفك. يفحص مسار الشروط المسجلة أولاً، ثم يستخدم التشابه النصي لترتيب النتائج. افتح تفاصيل المنحة لمعرفة الشروط المستوفاة والمعلومات التي تحتاج إلى تحقق."
        if rtl else
        "Your profile is ready. MASAR checks recorded requirements first, then uses text similarity to rank results. Open a scholarship to review passed requirements and items that still need verification."
    )
    if not profile: st.info(tr("no_profile"))
    else:
        result_counts = {
            "eligible": sum(x["status"] == "Eligible" for x in matches),
            "needs": sum(x["status"] == "Needs Information" for x in matches),
        }
        fingerprint = profile_fingerprint(profile)
        add_masar_notification(
            f"matches-ready:{fingerprint}",
            "اكتمل تحليل ملفك", f"راجع النتائج: {result_counts['eligible']} فرص مستوفاة مبدئيًا و{result_counts['needs']} فرص تحتاج إلى معلومات أو تحقق.",
            "Your profile analysis is ready", f"Review your results: {result_counts['eligible']} potentially eligible options and {result_counts['needs']} that need more information or verification.", "🎯",
        )
        c1,c2,c3 = st.columns(3)
        c1.metric(tr("passed"), sum(x["status"]=="Eligible" for x in matches))
        c2.metric(tr("missing"), sum(x["status"]=="Needs Information" for x in matches))
        c3.metric(tr("failed"), sum(x["status"]=="Not Eligible" for x in matches))
        status_chart = pd.DataFrame({"Status": [term("Potentially eligible", "مستوفاة مبدئياً"), term("Needs information", "تحتاج معلومات"), term("Not eligible", "غير مستوفاة")], "Count": [sum(x["status"]=="Eligible" for x in matches), sum(x["status"]=="Needs Information" for x in matches), sum(x["status"]=="Not Eligible" for x in matches)]}).set_index("Status")
        st.bar_chart(status_chart, height=180)
        filt = st.selectbox(tr("status"), [tr("any"), status_label("Eligible"), status_label("Needs Information"), status_label("Not Eligible")])
        for item in matches:
            if filt != tr("any") and filt != status_label(item["status"]): continue
            scholarship_card(item, item)
            with st.expander(tr("why")):
                for title, arr in [(tr("passed"),item["reasons"]),(tr("failed"),item["failed"]),(tr("missing"),item["missing"])]:
                    if arr:
                        st.markdown(f"**{title}**")
                        for reason in arr: st.write("• " + localize_reason(reason))
        export = pd.DataFrame([{"scholarship_id":x["scholarship_id"],"scholarship_name":x["scholarship_name"],"status":x["status"],"rule_score":x["rule_score"],"text_similarity":x["ai_similarity"]} for x in matches])
        st.download_button("Download matching results CSV" if not rtl else "تنزيل نتائج المطابقة CSV", export.to_csv(index=False).encode("utf-8-sig"), "masar_matches.csv", "text/csv")

elif page == tr("nav")[4]:
    item = get_by_id(st.session_state.selected_id) if st.session_state.selected_id else None
    if item:
        render_details(item)
    else:
        st.markdown(f"## {tr('details_page')}")
        selected = st.selectbox(tr("select_scholarship"), [str(x["scholarship_id"]) for x in records], format_func=lambda sid: get_by_id(sid)["scholarship_name"])
        if st.button(tr("details"), type="primary"):
            st.session_state.selected_id = selected
            st.rerun()

elif page == tr("nav")[5]:
    st.markdown(f"## {tr('journey_title')}")
    st.caption(tr("journey_desc"))
    journey_ids = [str(x["scholarship_id"]) for x in records]
    if st.session_state.journey_scholarship_id not in journey_ids:
        st.session_state.journey_scholarship_id = journey_ids[0] if journey_ids else None

    # Choose which scholarship this journey follows.
    select_col, confirm_col = st.columns([3, 1])
    with select_col:
        journey_sid = st.selectbox(
            tr("select_scholarship"), journey_ids,
            index=journey_ids.index(st.session_state.journey_scholarship_id) if st.session_state.journey_scholarship_id in journey_ids else 0,
            format_func=lambda sid: get_by_id(sid)["scholarship_name"],
        ) if journey_ids else None
    st.session_state.journey_scholarship_id = journey_sid
    with confirm_col:
        st.write("")
        confirm_label = "Use for my journey" if not rtl else "اعتماد للرحلة"
        if st.button(confirm_label, key="confirm_journey_scholarship", use_container_width=True, disabled=not bool(journey_sid)):
            mark_journey_task(journey_sid, 5, True)
            st.success("Scholarship selected for this journey." if not rtl else "تم اعتماد المنحة لهذه الرحلة.")

    station_names = tr("station")
    station_desc = tr("station_desc")
    task_ranges = [range(0, 2), range(2, 4), range(4, 6), range(6, 9), range(9, 12), range(12, 15)]
    task_labels = tr("tasks")
    done = st.session_state.journey_done
    prefix = f"{journey_sid}:"

    # Profile tasks are completed only when the saved profile passes validation.
    required_profile_fields = ("full_name", "target_country", "degree_level", "preferred_study_level", "major", "gpa", "english_level")
    profile_ready = (
        bool(st.session_state.profile)
        and all(st.session_state.profile.get(field) not in (None, "") for field in required_profile_fields)
        and not validate_student(st.session_state.profile)
    )
    if journey_sid:
        done[f"{journey_sid}:0"] = profile_ready
        done[f"{journey_sid}:1"] = profile_ready
        # Comparing two or more records is an observable action.
        if len(st.session_state.compare_ids) >= 2:
            done[f"{journey_sid}:4"] = True
        st.session_state.journey_done = done

    station_sizes = [len(x) for x in task_ranges]
    station_done = [sum(bool(done.get(f"{journey_sid}:{task}")) for task in task_range) for task_range in task_ranges]
    completed_stations = sum(count == size for count, size in zip(station_done, station_sizes))
    total_done = sum(station_done)
    notify_journey_progress(journey_sid, total_done, 15)
    overall = round(total_done / 15 * 100)
    st.markdown(f"<div class='panel'><div style='display:flex;justify-content:space-between;gap:16px;align-items:center;flex-wrap:wrap'><div><div class='section-kicker'>{tr('overall_progress')}</div><h2 style='margin:5px 0'>{overall}%</h2><span style='color:#756b7d;font-size:13px'>{completed_stations}/6 {tr('journey_done')}</span></div><div style='min-width:180px;flex:1'><div style='height:10px;background:#eee8f2;border-radius:99px;overflow:hidden'><div style='height:100%;width:{overall}%;background:linear-gradient(90deg,#76529b,#d6b77a);border-radius:99px'></div></div><small style='color:#756b7d'>{total_done}/15 {'مهام' if rtl else 'tasks'}</small></div></div></div>", unsafe_allow_html=True)

    # The SVG is a visual overview; the actual station buttons below perform navigation.
    path_d = "M65 150 C150 20 250 20 330 120 S500 220 590 105 S750 10 835 100"
    nodes = [(65,150),(220,55),(390,143),(555,153),(700,48),(835,100)]
    circles = []
    for i, (x, y) in enumerate(nodes):
        complete = station_done[i] == station_sizes[i]
        fill = "#4c8a65" if complete else ("#553477" if i == st.session_state.journey_station else "#b9a2d1")
        radius = 29 if i == st.session_state.journey_station else 23
        label = "✓" if complete else str(i+1)
        circles.append(f"<circle cx='{x}' cy='{y}' r='{radius}' fill='{fill}' stroke='white' stroke-width='6'/><text x='{x}' y='{y+6}' fill='white' font-size='17' font-weight='700' text-anchor='middle'>{label}</text>")
    road_svg = f"<div class='road-wrap'><svg class='road-svg' viewBox='0 0 900 220' role='img' aria-label='Six-stage student journey overview'><path d='{path_d}' fill='none' stroke='#ded4e6' stroke-width='30' stroke-linecap='round'/><path d='{path_d}' fill='none' stroke='#fff' stroke-width='3' stroke-dasharray='12 12' stroke-linecap='round'/>{''.join(circles)}</svg></div>"
    st.markdown(road_svg, unsafe_allow_html=True)

    action_labels = (
        ["Open academic profile", "Explore scholarships", "Compare scholarships", "Open document checklist", "Prepare application", "Track application"]
        if not rtl else
        ["افتح الملف الأكاديمي", "استكشف المنح", "قارن المنح", "افتح قائمة المستندات", "جهّز طلبك", "تابع الطلب"]
    )
    cols = st.columns(3)
    for i, (col, name) in enumerate(zip(cols * 2, station_names)):
        with col:
            active = st.session_state.journey_station == i
            complete = station_done[i] == station_sizes[i]
            css_state = "complete" if complete else ("active" if active else "available")
            state_label = tr("journey_done") if complete else (tr("journey_current") if active else f"{station_done[i]}/{station_sizes[i]}")
            safe_name = html.escape(str(name))
            safe_desc = html.escape(str(station_desc[i]))
            st.markdown(f"<div class='station-card {css_state}'><div class='station-num'>{'✓' if complete else i+1}</div><b>{safe_name}</b><p style='font-size:12px;color:#766b7d;min-height:36px'>{safe_desc}</p><div style='height:6px;background:#eee8f2;border-radius:99px;overflow:hidden'><div style='height:100%;width:{station_done[i]/station_sizes[i]*100}%;background:#76529b'></div></div><small style='color:#756b7d'>{state_label}</small></div>", unsafe_allow_html=True)
            if st.button(action_labels[i], key=f"station_{i}", use_container_width=True, type="primary" if active else "secondary"):
                open_journey_station(i, journey_sid)

    idx = st.session_state.journey_station
    st.markdown(f"### {station_names[idx]}")
    st.write(station_desc[idx])
    st.markdown(f"**{tr('station_progress')}:** {station_done[idx]}/{station_sizes[idx]}")
    st.progress(station_done[idx]/station_sizes[idx])
    if idx == 0:
        if profile_ready:
            st.success("Your academic profile is saved and validated." if not rtl else "تم حفظ ملفك الأكاديمي والتحقق من بياناته.")
        else:
            st.info("Complete and save your academic profile to finish this station. Its progress updates automatically." if not rtl else "أكمل ملفك الأكاديمي واحفظه لإتمام هذه المحطة. سيُحدّث التقدم تلقائيًا.")
            profile_button = "Go to academic profile" if not rtl else "الانتقال إلى الملف الأكاديمي"
            if st.button(profile_button, key="journey_profile_action", type="primary"):
                open_journey_station(0, journey_sid)
    else:
        for task_id in task_ranges[idx]:
            key = f"{journey_sid}:{task_id}"
            checked = st.checkbox(
                task_labels[task_id], value=bool(done.get(key, False)),
                key=f"journey_{journey_sid}_{task_id}",
                on_change=sync_journey_task, args=(journey_sid, task_id),
            )
            done[key] = checked
    st.session_state.journey_done = done
    total_done = sum(bool(v) for k, v in done.items() if k.startswith(prefix))
    st.progress(total_done/15, text=f"{tr('progress')}: {total_done}/15")
    st.markdown(f"<div class='note'>{tr('status_note')}</div>", unsafe_allow_html=True)
    statuses = ["Not submitted", "In progress", "Submitted by me", "Accepted (confirmed)", "Not selected (confirmed)"]
    status_ar_list = [tr("not_submitted"), tr("in_progress"), tr("submitted"), tr("accepted"), tr("rejected")]
    current = st.session_state.application_status.get(journey_sid or "general", statuses[0])
    current_label = status_ar_list[statuses.index(current)] if rtl and current in statuses else current
    opts = status_ar_list if rtl else statuses
    if current_label not in opts:
        current_label = opts[0]
    choice = st.selectbox("Application status" if not rtl else "حالة الطلب", opts, index=opts.index(current_label), key=f"application_status_{journey_sid or 'general'}")
    new_status = statuses[opts.index(choice)]
    previous_status = st.session_state.application_status.get(journey_sid or "general", statuses[0])
    st.session_state.application_status[journey_sid or "general"] = new_status
    if new_status != previous_status:
        status_ar = status_ar_list[statuses.index(new_status)]
        add_masar_notification(
            f"application-status:{journey_sid or 'general'}:{new_status}",
            "تم تحديث حالة الطلب", f"تم حفظ الحالة التي اخترتها: {status_ar}. تابع أي رسائل أو مواعيد من الجهة الرسمية.",
            "Application status updated", f"Your selected status was saved: {new_status}. Keep following messages and dates from the official provider.", "📌",
        )
    st.download_button("Download journey plan JSON" if not rtl else "تنزيل خطة الرحلة JSON", json.dumps({"done": done, "application_status": st.session_state.application_status}, ensure_ascii=False, indent=2), "masar_journey.json", "application/json")

elif page == tr("nav")[6]:
    st.markdown(f"## {tr('compare_title')}")
    ids = [str(x) for x in st.session_state.compare_ids if get_by_id(x)]
    all_options = {str(x["scholarship_id"]): x["scholarship_name"] for x in records}
    selected = st.multiselect(tr("choose_compare"), list(all_options.keys()), default=ids[:4], format_func=lambda sid: all_options[sid])
    if len(selected) > 4:
        st.warning(tr("compare_limit"))
        selected = selected[:4]
    st.session_state.compare_ids = selected
    st.caption(tr("compare_limit"))
    if len(selected) >= 2:
        compare_signature = "-".join(sorted(selected))
        add_masar_notification(
            f"comparison-ready:{compare_signature}",
            "أصبحت المقارنة جاهزة", "اخترت فرصتين أو أكثر. قارن التمويل والشروط والمواعيد قبل اتخاذ قرارك.",
            "Your comparison is ready", "You selected two or more options. Compare funding, requirements and deadlines before deciding.", "⚖️",
        )
    selected_records = [get_by_id(sid) for sid in selected]
    if len(selected_records) >= 2:
        fields = [
            (term("University", "الجامعة"), "university"), (term("Country", "الدولة"), "country"), (term("Study level", "المرحلة الدراسية"), "study_level"),
            (term("Eligible degrees", "المؤهلات المقبولة"), "eligible_degrees"), (term("Eligible majors", "التخصصات المقبولة"), "eligible_majors"),
            (term("Minimum academic average", "الحد الأدنى للمعدل الدراسي"), "min_gpa"), (term("Recorded basis", "المقياس المسجل للحد"), "gpa_scale"), (term("Language test", "اختبار اللغة"), "english_test"),
            (term("Minimum language score", "الحد الأدنى لدرجة اللغة"), "min_english_score"), (term("Funding", "التمويل"), "funding_type"),
            (term("Tuition coverage", "تغطية الرسوم"), "tuition_coverage"), (term("Living allowance", "بدل المعيشة"), "living_allowance"),
            (term("Application fee", "رسوم التقديم"), "application_fee"), (term("Deadline", "الموعد النهائي"), "deadline"),
            (term("Documents", "المستندات"), "required_documents"), (term("Verification", "التحقق"), "verification_status"),
        ]
        data = {}
        for item in selected_records:
            data[item["scholarship_name"]] = {label: ", ".join(map(str,item.get(key) or [])) if isinstance(item.get(key),list) else money_or_unknown(item.get(key)) for label,key in fields}
        comparison_frame = pd.DataFrame(data)
        st.dataframe(comparison_frame, use_container_width=True, height=min(620, 46 * (len(comparison_frame) + 1)), hide_index=True)
        st.download_button(
            term("Download comparison CSV", "تنزيل المقارنة CSV"),
            comparison_frame.to_csv(index=True).encode("utf-8-sig"),
            "masar_scholarship_comparison.csv", "text/csv",
        )
    else:
        st.info("Select at least two scholarships." if not rtl else "اختر منحتين على الأقل لعرض المقارنة.")

elif page == tr("nav")[7]:
    st.markdown(f"## {term('Saved scholarships', 'المنح المحفوظة')}")
    saved_records = [get_by_id(sid) for sid in st.session_state.saved_ids if get_by_id(sid)]
    if not saved_records:
        st.info(term("You have not saved any scholarships yet.", "لم تحفظ أي منحة بعد. يمكنك حفظ الفرص من صفحة الاستكشاف."))
    else:
        st.caption(f"{len(saved_records)} {tr('results')}")
        for saved_item in saved_records:
            saved_match = next((x for x in matches if str(x['scholarship_id']) == str(saved_item['scholarship_id'])), None)
            scholarship_card(saved_item, saved_match)

elif page == tr("nav")[8]:
    head_col, clear_col = st.columns([0.78, 0.22])
    with head_col:
        st.markdown(f"## {tr('assistant_title')}")
        st.caption(tr("assistant_hint"))
    with clear_col:
        if st.session_state.chat and st.button(tr("clear"), key="clear_assistant_chat", use_container_width=True):
            st.session_state.chat = []
            st.rerun()

    st.markdown(
        "<div class='note' style='padding:13px 17px;border-radius:16px;margin:4px 0 14px'>"
        "🧭 <b>مساعد مسار المحلي</b> · يقرأ دليل المنح وبيانات جلستك، ولا يستخدم Gemini أو أي خدمة ذكاء اصطناعي خارجية. "
        "إذا لم يجد معلومة مؤكدة في المنصة، سيخبرك بدل التخمين.</div>"
        if rtl else
        "<div class='note' style='padding:13px 17px;border-radius:16px;margin:4px 0 14px'>"
        "🧭 <b>MASAR Local Assistant</b> · Uses the catalog and your current session, with no Gemini or external AI service. "
        "When it cannot verify an answer from the platform, it will say so rather than guess.</div>",
        unsafe_allow_html=True,
    )

    def generate_chat_reply(user_message: str) -> str:
        """Answer with the local MASAR knowledge base and active session data."""
        with st.spinner("أراجع معلومات مسار وبيانات جلستك..." if rtl else "Checking MASAR knowledge and your session data..."):
            return ask_masar(
                user_message,
                profile=profile,
                matches=matches,
                catalog=records,
                history=st.session_state.chat[:-1],
                language=st.session_state.lang,
                saved_ids=st.session_state.saved_ids,
                compare_ids=st.session_state.compare_ids,
                journey_done=st.session_state.journey_done,
            )

    def send_assistant_question(question: str) -> None:
        cleaned = str(question or "").strip()
        if not cleaned:
            return
        st.session_state.chat.append({"role": "user", "content": cleaned})
        reply = generate_chat_reply(cleaned)
        st.session_state.chat.append({"role": "assistant", "content": reply})
        st.rerun()

    if not st.session_state.chat:
        with st.chat_message("assistant", avatar="🧭"):
            st.markdown(
                "أهلًا بك! أنا مساعد مسار. أقدر أشرح لك صفحات المنصة، أراجع بيانات جلستك، وأبحث في دليل المنح التجريبي. "
                "ابدأ باختيار موضوع أو اكتب سؤالك بطريقتك."
                if rtl else
                "Welcome! I'm the MASAR assistant. I can explain platform pages, review your current session, and search the demo scholarship catalog. Choose a topic or ask in your own words."
            )
        st.markdown("**جرّب تبدأ من هنا**" if rtl else "**Try one of these starting points**")
        starter_questions = (
            ["كيف أبدأ في مسار؟", "ما المعلومات المطلوبة في ملفي؟", "كيف تعمل مطابقة المنح؟", "ما المنح الموجودة في الدليل؟"]
            if rtl else
            ["How do I get started with MASAR?", "What information does my profile need?", "How does matching work?", "What scholarships are in the catalog?"]
        )
        for row_start in range(0, len(starter_questions), 2):
            cols = st.columns(2)
            for offset, col in enumerate(cols):
                question_index = row_start + offset
                if question_index < len(starter_questions):
                    with col:
                        label = starter_questions[question_index]
                        if st.button(label, key=f"masar_starter_{question_index}", use_container_width=True):
                            send_assistant_question(label)
    else:
        for entry in st.session_state.chat:
            avatar = "🧭" if entry["role"] == "assistant" else "👤"
            with st.chat_message(entry["role"], avatar=avatar):
                st.markdown(entry["content"])

        last_user_question = next(
            (str(entry.get("content", "")) for entry in reversed(st.session_state.chat) if entry.get("role") == "user"),
            "",
        ).casefold()
        if any(term in last_user_question for term in ("ملفي", "profile", "المعلومات الناقصة", "بياناتي")):
            followup_questions = ["كيف تعمل المطابقة؟", "كيف أعدّل ملفي؟"] if rtl else ["How does matching work?", "How do I edit my profile?"]
        elif any(term in last_user_question for term in ("مطابقة", "الأهلية", "matching", "eligible", "match")):
            followup_questions = ["ماذا تعني تحتاج معلومات؟", "ما معنى مستوفٍ مبدئيًا؟"] if rtl else ["What does Needs Information mean?", "What does Potentially eligible mean?"]
        elif any(term in last_user_question for term in ("منحة", "منح", "scholarship", "documents", "المستندات", "deadline", "الموعد")):
            followup_questions = ["كيف أقارن بين المنح؟", "كيف أحفظ منحة؟"] if rtl else ["How do I compare scholarships?", "How do I save a scholarship?"]
        else:
            followup_questions = ["كيف أتابع رحلتي؟", "كيف أنزّل نسخة احتياطية؟"] if rtl else ["How do I track my journey?", "How do I download a backup?"]

        st.caption("تابع من هنا" if rtl else "Keep exploring")
        follow_cols = st.columns(2)
        for index, (col, suggestion) in enumerate(zip(follow_cols, followup_questions)):
            with col:
                if st.button(suggestion, key=f"masar_followup_{len(st.session_state.chat)}_{index}", use_container_width=True):
                    send_assistant_question(suggestion)

    prompt = st.chat_input("اسأل مسار عن المنصة أو المنح الموجودة في دليله..." if rtl else "Ask MASAR about the platform or scholarships in its catalog...")
    if prompt and prompt.strip():
        send_assistant_question(prompt)

st.divider()
st.caption(term("MASAR AI · Demo prototype. Eligibility analysis is informational, not an admission decision. Verify every requirement with the official provider.", "MASAR AI · نموذج تجريبي. تحليل الأهلية إرشادي وليس قرار قبول. تحقق من كل شرط لدى الجهة الرسمية."))
