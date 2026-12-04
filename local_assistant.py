"""Local, no-API assistant for the MASAR prototype.

The assistant retrieves grounded answers from a bilingual knowledge base and
uses the live in-session profile, scholarship catalog, matching results, saved
items and journey progress to answer product-specific questions. It does not
call a network service or claim to be a generative language model.
"""
from __future__ import annotations

import json
import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
except Exception:  # pragma: no cover - standard-library fallback for minimal installs
    TfidfVectorizer = None
    cosine_similarity = None


def _normalize(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value or "")).casefold()
    text = re.sub(r"[\u064b-\u065f\u0670]", "", text)
    text = text.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"}))
    # Keep Arabic letters/digits and Latin text; remove Arabic and Latin punctuation.
    text = re.sub(r"[^a-z0-9\u0621-\u064a\u0660-\u0669\s]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


_STOP = {
    "من", "في", "على", "الى", "عن", "ما", "ماذا", "كيف", "هل", "انا", "اريد", "ابي",
    "اشتي", "ممكن", "لي", "مع", "هذا", "هذه", "ذلك", "التي", "الذي", "هو", "هي",
    "طيب", "لو", "بس", "يعني", "ايش", "ليش", "كم", "هل", "the", "and", "for", "with",
    "from", "that", "this", "what", "how", "can", "i", "my", "me", "please", "about",
    "are", "is", "to", "of", "in", "on", "a", "an", "do", "does", "it", "your",
}

_ALIASES = {
    "بريطانيا": "united kingdom", "بريطان": "united kingdom", "انجلترا": "united kingdom",
    "المملكه المتحده": "united kingdom", "امريكا": "united states", "الولايات المتحده": "united states",
    "المانيا": "germany", "كندا": "canada", "تركيا": "turkey", "فرنسا": "france",
    "طب": "medicine", "الطب": "medicine", "طبي": "medicine", "هندسه": "engineering",
    "هندسي": "engineering", "حاسوب": "computer science", "كمبيوتر": "computer science",
    "علوم الحاسوب": "computer science", "ذكاء اصطناعي": "artificial intelligence",
    "الذكاء الاصطناعي": "artificial intelligence", "ذكاء": "artificial intelligence",
    "ai": "artificial intelligence", "uk": "united kingdom", "usa": "united states", "us": "united states",
    "اصطناعي": "artificial intelligence", "علوم البيانات": "data science",
    "امن سيبراني": "cybersecurity", "امن المعلومات": "cybersecurity",
    "ماجستير": "master", "بكالوريوس": "bachelor", "دكتوراه": "phd",
    "منحه": "scholarship", "منح": "scholarship", "بعثه": "scholarship",
    "رسوم": "tuition fee", "تمويل كامل": "full funding", "مموله بالكامل": "full funding",
}


def _tokens(value: Any) -> set[str]:
    normalized = _normalize(value)
    # Long aliases are expanded before token-level matching.
    expanded = normalized
    for source, target in sorted(_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
        expanded = expanded.replace(_normalize(source), target)
    result = set()
    for token in expanded.split():
        token = token.strip()
        if not token:
            continue
        # Strip one common attached Arabic prefix, then expand any single-token alias.
        for prefix in ("وال", "بال", "كال", "فال", "لل", "ال", "ل", "ب", "و"):
            if token.startswith(prefix) and len(token) - len(prefix) >= 3:
                token = token[len(prefix):]
                break
        alias = _ALIASES.get(token)
        candidates = alias.split() if alias else [token]
        for candidate in candidates:
            if len(candidate) > 1 and candidate not in _STOP:
                result.add(candidate)
    return result


# Each record includes multiple ways a student might ask the same question.
# Answers describe only features that exist in this prototype.
_KB = [
    {
        "id": "about", "ar_q": ["ما هي مسار", "ايش هي منصة مسار", "ما الهدف من المنصة", "عرفني على مسار", "ما الذي تقدمه مسار"],
        "en_q": ["what is masar", "what does the platform do", "introduce masar", "what is this platform for"],
        "ar": "مسار منصة تجريبية لاكتشاف المنح الدراسية ومراجعة مدى توافق شروطها مع الملف الأكاديمي للطالب. تتيح استكشاف دليل المنح، تحليل الأهلية، مقارنة الفرص، حفظ المنح، وتنظيم خطوات الاستعداد للتقديم.",
        "en": "MASAR is a scholarship-discovery prototype. It lets students explore a scholarship catalog, review eligibility against an academic profile, compare and save opportunities, and organize preparation steps.",
    },
    {
        "id": "start", "ar_q": ["كيف ابدأ في مسار", "من وين ابدأ", "ايش اول خطوة", "كيف استخدم المنصة", "كيف ابدأ رحلتي"],
        "en_q": ["how do i start", "where should i begin", "how do i use masar", "what is my first step"],
        "ar": "ابدأ من **الملف الأكاديمي**: أدخل مؤهلك الحالي، والمرحلة التي تريد دراستها، والتخصص، ومعدلك من 100، ومستوى الإنجليزية والدولة المفضلة. احفظ الملف، ثم افتح **المنح المناسبة لي** لمراجعة النتائج وأسباب التوافق.",
        "en": "Start with **Academic profile**. Enter your current qualification, target study level, major, academic average out of 100, English level, and preferred country. Save the profile, then open **My matches** to review results and matching reasons.",
    },
    {
        "id": "profile", "ar_q": ["كيف انشئ الملف الاكاديمي", "كيف اعبي بياناتي", "ايش البيانات المطلوبة في الملف", "ما المعلومات التي ادخلها", "كيف احفظ ملفي", "كيف اعدل ملفي", "كيف احدث الملف الاكاديمي", "هل اقدر اغير بيانات الملف"],
        "en_q": ["how do i create my academic profile", "what profile information is needed", "which details should i enter", "how do i save my profile", "how do i edit my profile", "how do i update my academic profile"],
        "ar": "أنشئ الملف من صفحة **ملفي الأكاديمي**. النموذج مقسّم إلى خطوات تشمل البيانات الأساسية، المؤهل الحالي والمرحلة المستهدفة، التخصص والاهتمامات، المعدل الدراسي من 100، ومستوى اللغة وبيانات الاختبار إن وجدت. يمكنك الرجوع لتعديل الخطوات السابقة، ثم راجع البيانات واضغط **حفظ الملف**.",
        "en": "Open **Academic profile**. The wizard covers basic details, current qualification and target study level, major and interests, academic average out of 100, and English proficiency or test details when available. You can return to edit previous steps, then choose **Save profile**.",
    },
    {
        "id": "privacy", "ar_q": ["هل بياناتي محفوظة", "هل تحفظون بياناتي", "هل يوجد حساب", "هل اقدر اسجل دخول", "هل معلوماتي خاصة", "هل البيانات تروح للسيرفر", "كيف احذف حسابي", "هل اقدر احذف حساب مسار", "كيف امسح بياناتي في مسار"],
        "en_q": ["are my details saved", "is there an account", "can i sign in", "where is my profile stored", "is my information private", "how do i delete my account", "can i delete my masar account"],
        "ar": "هذه النسخة لا تحتوي على حسابات أو تسجيل دخول أو قاعدة بيانات دائمة للمستخدمين. الملف والتقدم والمحادثة تبقى في جلسة Streamlit الحالية، وقد تضيع عند انتهاء الجلسة أو إعادة تشغيلها. استخدم **تنزيل نسخة احتياطية لمساحتي** للاحتفاظ بنسخة JSON، واحفظها في مكان خاص.",
        "en": "This prototype has no accounts, sign-in, or persistent per-user database. Your profile, progress, and chat live in the current Streamlit session and may be lost when the session ends or restarts. Use **Download workspace backup** to export a JSON copy and store it privately.",
    },
    {
        "id": "matching", "ar_q": ["كيف تعمل المطابقة", "كيف تختار مسار المنح المناسبة", "على اي اساس تظهر المنح", "كيف تحسبون التوافق", "كيف يعرف النظام ان المنحة تناسبني"],
        "en_q": ["how does matching work", "how are scholarships matched", "how do you calculate fit", "why is a scholarship recommended"],
        "ar": "تعمل المطابقة على مرحلتين: أولاً يفحص محرك القواعد الشروط المسجلة مثل المؤهل والمرحلة والتخصص والمعدل ومتطلبات اللغة، ثم يساعد التشابه النصي في ترتيب النتائج. درجة التشابه ليست احتمال قبول، ولا تتجاوز شرط أهلية غير مستوفى.",
        "en": "Matching has two stages. First, a rule-based engine checks recorded requirements such as qualification, study level, major, GPA, and language requirements. Text similarity then helps rank results. The similarity score is not an admission probability and cannot override a failed requirement.",
    },
    {
        "id": "statuses", "ar_q": ["ماذا تعني مستوفى مبدئيا", "ما معنى تحتاج معلومات", "ما معنى غير مستوف", "اشرح حالات الاهلية", "ما الفرق بين حالات المطابقة"],
        "en_q": ["what do the eligibility statuses mean", "what does potentially eligible mean", "what does needs information mean", "what does not eligible mean"],
        "ar": "حالات المطابقة ثلاث: **مستوفٍ مبدئياً** تعني أن الشروط المعروفة في السجل تبدو مستوفاة؛ **تحتاج معلومات** تعني أن بعض البيانات أو متطلبات المنحة غير متاحة للحكم؛ **غير مستوفٍ** تعني وجود شرط مسجل لا يتوافق مع بيانات الملف. راجع أسباب النجاح والنقص وعدم التوافق في تفاصيل النتيجة.",
        "en": "There are three statuses: **Potentially eligible** means the known recorded requirements appear to be met; **Needs information** means data is missing or unclear; **Not eligible** means a recorded requirement conflicts with the profile. Review the passed, missing, and failed checks shown with each result.",
    },
    {
        "id": "similarity", "ar_q": ["هل نسبة التوافق تعني فرصة قبولي", "هل درجة التشابه احتمال قبول", "ما معنى نسبة التشابه", "هل 90 بالمئة يعني انقبل", "هل تضمنون القبول"],
        "en_q": ["is the match score my chance of admission", "does 90 percent mean i will be accepted", "is similarity an acceptance probability", "do you guarantee admission"],
        "ar": "لا. نسبة التشابه النصي تُستخدم لترتيب النتائج فقط، وليست نسبة قبول أو ضماناً للحصول على المنحة. قرار القبول يعود للجهة المانحة بعد مراجعة الطلب الكامل.",
        "en": "No. Text similarity is used only to rank results. It is not an admission probability or a funding guarantee. The scholarship provider makes the final decision after reviewing the full application.",
    },
    {
        "id": "discover", "ar_q": ["كيف ابحث عن المنح", "كيف استكشف الفرص", "كيف استخدم الفلاتر", "كيف اصفّي المنح حسب الدولة", "كيف ابحث حسب التخصص"],
        "en_q": ["how do i search scholarships", "how do filters work", "how can i filter by country", "how do i find opportunities by major"],
        "ar": "افتح صفحة **استكشاف المنح**. يمكنك البحث باسم المنحة أو الجامعة أو الدولة أو التخصص، ثم استخدام الفلاتر حسب الدولة والمرحلة الدراسية ونوع التمويل والتخصص وحالة الموعد النهائي. افتح بطاقة المنحة لعرض التفاصيل.",
        "en": "Open **Discover scholarships**. Search by scholarship name, university, country, or major, then filter by country, study level, funding type, major, and deadline status. Open a scholarship card to view its details.",
    },
    {
        "id": "demo", "ar_q": ["هل المنح حقيقية", "هل الدليل محدث", "هل هذه منح فعلية", "هل المعلومات موثوقة", "هل المنح مفتوحة"],
        "en_q": ["are these real scholarships", "is the catalog current", "are these live opportunities", "is the information verified", "are applications open"],
        "ar": "تنبيه مهم: الدليل المرفق في هذا النموذج يحتوي على **40 سجلاً تجريبياً مصطنعاً**، منها 20 بحدود معدل من 100 و20 بسجلات قديمة على مقياس 4.0، وليس دليلاً حياً لمنح مفتوحة أو موثقة. لا تستخدم هذه السجلات لاتخاذ قرار تقديم فعلي. تحقّق دائماً من المعلومات لدى الموقع الرسمي للجهة المانحة.",
        "en": "Important: the bundled catalog contains **40 synthetic demo records**: 20 have minimum averages on a 0–100 basis and 20 retained legacy 4.0-scale thresholds. It is not a live or verified list of open scholarships. Do not use these records to make real application decisions. Verify every detail with the scholarship provider's official website.",
    },
    {
        "id": "documents", "ar_q": ["ما المستندات المطلوبة", "كيف اعرف الاوراق المطلوبة", "اين اجد الوثائق", "كيف اجهز مستندات التقديم", "كيف اجهز اوراقي", "ما هي الاوراق"],
        "en_q": ["what documents are required", "where can i find required documents", "how do i prepare documents", "which papers do i need"],
        "ar": "افتح تفاصيل المنحة ثم قسم **المستندات المطلوبة**. قد تختلف القائمة من منحة إلى أخرى. اعتبر المعلومات في هذا النموذج تجريبية، وراجع قائمة الجهة الرسمية قبل تجهيز أي طلب.",
        "en": "Open the scholarship details and review **Required documents**. The list can differ by opportunity. Treat the prototype data as demo information and confirm the official provider's checklist before preparing an application.",
    },
    {
        "id": "deadline", "ar_q": ["متى اخر موعد للتقديم", "كيف اعرف الموعد النهائي", "اين يظهر الديدلاين", "هل انتهى موعد المنحة", "ما موعد التقديم"],
        "en_q": ["when is the deadline", "where can i see the deadline", "has the deadline passed", "what is the application deadline"],
        "ar": "يظهر الموعد المسجل في بطاقة المنحة وصفحتها التفصيلية، كما يمكنك تصفية النتائج إلى مواعيد قادمة أو منتهية أو غير مسجلة. لأن بيانات هذا النموذج تجريبية، يجب التأكد من الموعد لدى الجهة الرسمية.",
        "en": "The recorded deadline appears on the scholarship card and details page. You can also filter results by upcoming, expired, or unlisted deadlines. Since this prototype uses demo records, confirm the date with the official provider.",
    },
    {
        "id": "funding", "ar_q": ["كيف اعرف نوع التمويل", "هل المنحة ممولة بالكامل", "هل تغطي الرسوم والمعيشة", "اين تفاصيل التمويل", "ما الذي تغطيه المنحة"],
        "en_q": ["how can i check the funding", "is the scholarship fully funded", "does it cover tuition and living costs", "where are funding details"],
        "ar": "افتح تفاصيل المنحة وراجع قسم **تفاصيل التمويل**. يعرض النموذج نوع التمويل وتغطية الرسوم وبدل المعيشة ورسوم التقديم والمدة عندما تكون هذه البيانات مسجلة. إذا كانت قيمة غير متوفرة فستظهر على أنها غير متاحة، ولا ينبغي افتراض أنها مشمولة.",
        "en": "Open the scholarship details and review **Funding details**. The prototype displays funding type, tuition coverage, living allowance, application fee, and duration when recorded. Missing values are not implied to be covered.",
    },
    {
        "id": "save", "ar_q": ["كيف احفظ منحة", "كيف اضيف المنحة للمفضلة", "اين المنح المحفوظة", "كيف ارجع للمنح التي اخترتها"],
        "en_q": ["how do i save a scholarship", "how do favorites work", "where are my saved scholarships", "how do i revisit saved opportunities"],
        "ar": "من بطاقة المنحة في صفحة الاستكشاف، اضغط **حفظ**. ستجد الفرص في صفحة **المنح المحفوظة**. الحفظ في هذه النسخة مرتبط بجلسة الاستخدام الحالية، لذلك نزّل نسخة احتياطية إذا أردت الاحتفاظ ببيانات مساحة العمل.",
        "en": "Choose **Save** on a scholarship card in Discover. Saved opportunities appear under **Saved scholarships**. In this prototype, saved items belong to the current session, so export a workspace backup if you want to keep your workspace data.",
    },
    {
        "id": "compare", "ar_q": ["كيف اقارن بين المنح", "كيف استخدم المقارنة", "كم منحة اقدر اقارن", "ما الحد الاقصى للمقارنة", "اين صفحة مقارنة المنح"],
        "en_q": ["how do i compare scholarships", "how does comparison work", "how many scholarships can i compare", "what is the comparison limit"],
        "ar": "أضف المنح التي تريدها إلى المقارنة من بطاقاتها أو افتح صفحة **المقارنة** واختر السجلات. يمكنك مقارنة **أربع منح كحد أقصى** في المرة الواحدة، وستظهر الحقول مثل الدولة والجامعة والمرحلة والتمويل والمواعيد والمستندات.",
        "en": "Add opportunities to comparison from their cards or open **Compare** and select them. You can compare **up to four scholarships** at a time. The table includes fields such as country, university, study level, funding, deadlines, and documents.",
    },
    {
        "id": "journey", "ar_q": ["ما هي خريطة الرحلة", "كيف تعمل رحلتي", "ما مراحل الرحلة", "كيف اتابع تقدمي", "ما الخطوات بعد اختيار المنحة"],
        "en_q": ["what is the journey map", "how does my journey work", "what are the journey stages", "how do i track my progress", "what happens after choosing a scholarship"],
        "ar": "صفحة **رحلتي** تنظّم الاستعداد عبر ست محطات: الملف الأكاديمي، اكتشاف الفرص، المقارنة والاختيار، تجهيز المستندات، تجهيز الطلب، ومتابعة الطلب. افتح كل محطة للوصول إلى الأداة المرتبطة بها وحدّث المهام التي أنجزتها.",
        "en": "The **Journey map** organizes preparation into six stations: academic profile, discovering opportunities, comparing and selecting, preparing documents, preparing the application, and tracking the application. Open a station to reach its related tool and update tasks as you complete them.",
    },
    {
        "id": "application", "ar_q": ["هل مسار يقدم الطلب بدالي", "هل المنصة ترسل طلب المنحة", "كيف ارسل الطلب", "كيف اسجل طلب المنحة", "هل اقدر اقدم من هنا", "هل اقدر اقدم من داخل مسار", "هل تتابعون القبول"],
        "en_q": ["does masar submit applications", "can masar apply for me", "how do i submit the application", "can i apply here", "can i apply inside masar", "does masar track admission decisions"],
        "ar": "لا. مسار لا يرسل طلبات التقديم ولا يتابع قرارات القبول تلقائياً. استخدم المنصة لتنظيم المعلومات والاستعداد، ثم أرسل طلبك بنفسك عبر الموقع الرسمي للجهة المانحة وسجّل الحالة بعد استلام تأكيد رسمي.",
        "en": "No. MASAR does not submit applications or automatically track admission decisions. Use it to organize information and preparation, then submit through the provider's official website yourself and update your status only after receiving official confirmation.",
    },
    {
        "id": "language", "ar_q": ["كيف اغير اللغة", "كيف احول المنصة للانجليزي", "هل المنصة تدعم العربية والانجليزية", "اين زر اللغة"],
        "en_q": ["how do i change language", "how can i switch to english", "does masar support arabic and english", "where is the language selector"],
        "ar": "يمكنك تغيير اللغة من قائمة **اللغة / Language** أعلى الشريط الجانبي. النموذج يدعم واجهتين: العربية والإنجليزية.",
        "en": "Use the **Language / اللغة** selector near the top of the sidebar. The prototype supports Arabic and English interfaces.",
    },
    {
        "id": "backup", "ar_q": ["كيف انزل نسخة احتياطية", "كيف احفظ بياناتي خارج الموقع", "كيف استعيد النسخة الاحتياطية", "كيف انقل مساحة العمل"],
        "en_q": ["how do i download a backup", "how do i export my data", "how can i restore a backup", "how do i move my workspace"],
        "ar": "من الشريط الجانبي اختر **تنزيل نسخة احتياطية لمساحتي** لحفظ الملف الأكاديمي والمنح المحفوظة والمقارنة وتقدم الرحلة والمحادثة في JSON. للاستعادة استخدم **استعادة نسخة احتياطية** واختر الملف السابق. احتفظ بالنسخة في مكان خاص.",
        "en": "Use **Download workspace backup** in the sidebar to export your profile, saved scholarships, comparison, journey progress, and chat to JSON. To restore it, choose **Restore workspace backup** and upload the file. Keep the backup private.",
    },
    {
        "id": "gpa", "ar_q": ["هل تحولون المعدل من خمسة الى اربعة", "هل يتم تحويل المعدل تلقائيا", "ماذا لو مقياس المعدل مختلف", "كيف اتعامل مع نظام المعدل"],
        "en_q": ["does masar convert my gpa", "is gpa automatically converted", "what if grading scales are different", "how are grading scales handled"],
        "ar": "أدخل المعدل الدراسي مباشرة من 0 إلى 100، مثل 95 أو 87.5، ولا تحتاج إلى اختيار مقياس. وقد تظهر بعض المنح بحد أدنى مسجل على مقياس مختلف؛ عندها يضعها مسار ضمن **تحتاج إلى تحقق** بدل تحويل الرقم دون معيار موثوق من الجهة المانحة.",
        "en": "Enter your academic average directly from 0 to 100, such as 95 or 87.5. No scale selection is needed. Some scholarships may list a minimum on a different basis; MASAR marks that requirement as needing verification instead of applying an unverified conversion.",
    },
    {
        "id": "uploads", "ar_q": ["هل اقدر ارفع سيرتي الذاتية", "هل يمكن رفع المستندات في مسار", "اين ارفع ملفات التقديم", "هل يوجد رفع ملفات", "هل ارفع الشهادات هنا"],
        "en_q": ["can i upload my cv", "can i upload documents in masar", "where do i upload application files", "does masar support file uploads"],
        "ar": "ميزة رفع ملفات التقديم أو إرسالها من داخل مسار غير متاحة في هذا النموذج الأولي. يمكنك مراجعة قائمة المستندات المسجلة في تفاصيل المنحة، وتجهيز ملفاتك بنفسك، ثم اتباع تعليمات الجهة المانحة على موقعها الرسمي.",
        "en": "Uploading or submitting application files inside MASAR is not available in this prototype. You can review the documents listed in scholarship details, prepare your files yourself, and follow the provider's instructions on its official website.",
    },
    {
        "id": "assistant", "ar_q": ["كيف يعمل مساعد مسار", "هل يحتاج المساعد مفتاح api", "هل يستخدم المساعد جيمني", "هل المساعد نموذج لغوي عام", "ما حدود مساعد مسار", "هل يجيب المساعد عن الاسئلة الخارجية"],
        "en_q": ["how does the masar assistant work", "does the assistant need an api key", "does masar use gemini", "is this a general language model", "what are the assistant limits", "can the assistant answer external questions"],
        "ar": "يعمل مساعد مسار داخل التطبيق دون Gemini أو مفتاح API أو اتصال بخدمة ذكاء اصطناعي خارجية. يسترجع إجابات من قاعدة معرفة عربية وإنجليزية، ويقرأ بيانات المنح والملف الأكاديمي ونتائج المطابقة في جلسة الاستخدام الحالية. هذه آلية استرجاع وقواعد وليست نموذجاً لغوياً توليدياً عاماً؛ لذلك يجيب عن وظائف مسار فقط ويرفض الأسئلة الخارجية أو غير المغطاة بدلاً من التخمين.",
        "en": "The MASAR assistant runs inside the app without Gemini, an API key, or an external AI service. It retrieves reviewed Arabic and English help answers and reads the current session's scholarship catalog, profile, and matching results. It is a retrieval-and-rules assistant, not a general-purpose generative language model, so it handles MASAR topics only and declines unrelated or unsupported questions rather than guessing.",
    },
    {
        "id": "no_match", "ar_q": ["لم تظهر لي منح مناسبة", "لم اجد منح", "ماذا افعل اذا لا توجد نتائج", "ليش ما ظهرت منح لي", "ليش ما تطلع لي منح", "ما لقيت اي منحة تناسبني", "ما طلعت لي نتائج", "ما في منح مناسبة لي"],
        "en_q": ["no scholarships match me", "i cannot find scholarships", "what if there are no results", "why are no matches displayed", "why am i not seeing scholarships"],
        "ar": "راجع أولاً اكتمال الملف ودقة التخصص والمرحلة والمعدل الدراسي من 100. جرّب توسيع فلاتر الدولة والتمويل والمرحلة في صفحة الاستكشاف. وقد تظهر بعض المنح بحاجة إلى تحقق إذا كان حدها الأدنى مسجلاً على مقياس مختلف. الدليل الحالي تجريبي ومحدود، لذلك عدم ظهور نتيجة لا يعني عدم وجود منح مناسبة في الواقع.",
        "en": "First, check that your profile is complete and that your major, target level, and academic average out of 100 are accurate. Broaden country, funding, and study-level filters in Discover. Some scholarships may need verification if their minimum is recorded on a different basis. The current catalog is a limited demo, so no result here does not mean no real-world opportunity exists.",
    },
]


# Build one bilingual vector index once. The sklearn dependency already exists
# in this project for scholarship matching; no new package is introduced.
_FAQ_VARIANTS: list[tuple[int, str]] = []
for index, entry in enumerate(_KB):
    for query in entry["ar_q"] + entry["en_q"]:
        _FAQ_VARIANTS.append((index, _normalize(query)))

_VECTOR = None
_MATRIX = None
if TfidfVectorizer is not None and _FAQ_VARIANTS:
    try:
        _VECTOR = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=1, sublinear_tf=True)
        _MATRIX = _VECTOR.fit_transform([query for _, query in _FAQ_VARIANTS])
    except Exception:  # pragma: no cover
        _VECTOR = _MATRIX = None


def _faq_match(question: str) -> tuple[dict[str, Any] | None, float]:
    normalized = _normalize(question)
    if not normalized:
        return None, 0.0
    if _VECTOR is not None and _MATRIX is not None and cosine_similarity is not None:
        try:
            scores = cosine_similarity(_VECTOR.transform([normalized]), _MATRIX).ravel()
            best_pos = int(scores.argmax())
            entry_index, _ = _FAQ_VARIANTS[best_pos]
            return _KB[entry_index], float(scores[best_pos])
        except Exception:
            pass
    # Lightweight fallback: phrase similarity against the same question bank.
    best_entry, best_score = None, 0.0
    for entry in _KB:
        for candidate in entry["ar_q"] + entry["en_q"]:
            score = SequenceMatcher(None, normalized, _normalize(candidate)).ratio()
            if score > best_score:
                best_entry, best_score = entry, score
    return best_entry, best_score


_AR_PLATFORM_MARKERS = (
    "ملفي الاكاديمي", "الملف الاكاديمي", "بيانات الملف الاكاديمي", "اكتمال الملف الاكاديمي",
    "مطابقاتي", "نتائج المطابقه", "المنح المناسبه لي", "المنح المحفوظه", "خريطه الرحله",
    "ما المعلومات الناقصه في ملفي", "ما المعلومات المطلوبه في ملفي", "كيف مسار يختار لي المنح", "كيف مسار تختار لي المنح", "كيف تختار مسار لي المنح",
    "ماذا تعني تحتاج معلومات", "ما معنى مستوفي مبدئيا", "ما معنى مستوف", "كيف تعمل مطابقه المنح", "كيف اتابع رحلتي",
    "كيف انزل نسخه احتياطيه", "كيف انزل نسخه احتياطيه لمساحتي", "ايش تقدمي في الرحله",
    "كيف اغير اللغه في مسار", "كيف اغير اللغه في MASAR", "ما هي مسار", "ايش هي منصه مسار", "عرفني على مسار",
    "تقرير pdf من مسار", "اصدر تقرير pdf من مسار",
    "خريطه مساري", "تقدمي في مسار", "نسخه احتياطيه لمساحتي", "مساحه العمل", "استكشاف المنح",
    "دليل المنح", "صفحه المنح", "صفحه الملف الاكاديمي", "زر اللغه", "مساعد مسار",
    "كيف يعمل مساعد مسار", "هل المنح حقيقيه", "هل هذه منح فعليه", "لم تظهر لي منح مناسبه",
    "لم اجد منح", "لماذا لا تظهر المنح", "ما معنى تحتاج معلومات", "حاله تحتاج معلومات",
    "حاله مستوفي مبدئيا", "تفاصيل سجل المنحه", "صفحه تفاصيل المنحه", "اين اجد الموعد النهائي",
    "اين اجد المستندات", "اين اجد تفاصيل المنحه", "كيف اعرف شروط المنحه", "نسبه التوافق",
    "نسبه التشابه", "فرصه قبولي في مسار", "كيف اغير لغه المنصه", "كيف اغير اللغه في المنصه",
    "تغيير لغه المنصه", "هل بياناتي محفوظه", "هل تحفظون بياناتي", "هل يوجد حساب في مسار",
    "هل اقدر اسجل دخول في مسار", "استعاده النسخه الاحتياطيه", "كيف احذف حسابي", "كيف امسح بياناتي في مسار",
    "حساب مسار", "كلمه المرور في مسار", "كيف استخدم مسار", "كيف ابدأ في مسار", "من وين ابدا في مسار",
    "كيف اقدم من هنا", "هل اقدر اقدم من هنا", "كيف ارسل طلب المنحه", "هل مسار يقدم الطلب",
    "هل المنصه ترسل طلب المنحه", "هل اقدر ارفع سيرتي الذاتيه", "هل يمكن رفع المستندات في مسار",
    "رفع ملفات التقديم في مسار", "ليش ما تطلع لي منح", "ما لقيت اي منحه تناسبني", "ما طلعت لي نتائج",
    "ماهي المنح المتاحه", "ما هي المنح المتاحه", "ما هي المنح الموجوده", "ما المنح الموجوده في الدليل",
    "كم منحه محفوظة عندي", "كم منحه حفظت", "كم عدد المنح المحفوظه", "كم منحه اخترت للمقارنه",
    "ما المنح الموجوده", "كيف اعدل ملفي", "كيف احدث الملف الاكاديمي", "كيف اسجل طلب المنحه",
    "كيف اقدم طلب المنحه", "هل ارسل الطلب من هنا", "كيف اتابع رحلتي في مسار",
)
_EN_PLATFORM_MARKERS = (
    "academic profile", "my academic profile", "profile completion", "my profile missing fields", "what information is missing from my profile", "my matches", "matching results",
    "what is masar", "what does masar do", "introduce masar", "how does masar choose scholarships", "how does masar select scholarships", "how do i change the language in masar", "export a pdf report from masar",
    "what information does my profile need", "how do i edit my profile", "what does needs information mean", "what does potentially eligible mean", "how do i track my journey", "how do i download a backup",
    "eligibility status", "saved scholarships", "scholarship catalog", "scholarship catalogue",
    "discover scholarships", "compare scholarships", "journey map", "workspace backup", "my workspace",
    "are these real scholarships", "no scholarships match me", "what if there are no results",
    "why are no matches displayed", "scholarship details", "how does matching work",
    "what does eligibility status mean", "change language in masar", "language selector",
    "are my details saved in masar", "is there an account in masar", "can i sign in to masar",
    "can i log in to masar", "restore workspace backup", "how do i restore my workspace",
    "masar assistant", "does the assistant use an api", "does masar use gemini",
    "where can i find the deadline in masar", "where can i see the documents in masar",
    "where are scholarship details in masar", "match score in masar", "similarity score in masar",
    "chance of admission in masar", "why am i not eligible", "how do i delete my account",
    "can i delete my masar account", "how do i edit my profile in masar", "how do i update my academic profile",
    "can i upload my cv", "can i upload documents in masar", "where do i upload application files",
    "why am i not seeing scholarships", "what scholarships are available", "show all scholarships",
    "what scholarships are in the catalog", "how many scholarships have i saved", "saved scholarships count", "how many scholarships are in my comparison", "does masar submit applications", "can i apply here",
    "can i apply inside masar", "how do i use masar", "how do i get started with masar",
    "where should i begin in masar", "how do i track my journey in masar",
)
_AR_FOLLOWUP_MARKERS = ("طيب وبعدها", "وبعدها", "وماذا عن", "وماذا", "طيب", "وضح", "اشرح اكثر", "كيف يعني", "والتمويل", "والمستندات", "والموعد")
_EN_FOLLOWUP_MARKERS = ("what about", "and the", "then what", "what next", "tell me more", "explain more", "and deadline", "and documents", "and funding")


def _has_known_scholarship_name(text: str, catalog: list[dict[str, Any]]) -> bool:
    normalized = _normalize(text)
    if not normalized:
        return False
    return any(
        (name := _normalize(record.get("scholarship_name"))) and name in normalized
        for record in (catalog or [])
    )


def _has_feature_intent(question: str) -> bool:
    """Recognize product actions without treating broad world questions as MASAR help."""
    q = _normalize(question)
    tokens = _tokens(question)
    padded_q = f" {q} "
    if any(f" {_normalize(marker)} " in padded_q for marker in _AR_PLATFORM_MARKERS + _EN_PLATFORM_MARKERS):
        return True

    # In-app scholarship actions and catalog searches.
    scholarship_terms = {"منحه", "منح", "بعثه", "scholarship", "scholarships", "opportunity", "opportunities"}
    action_terms = {
        "احفظ", "احفظها", "احفظه", "حفظ", "حفظت", "محفوظه", "المحفوظ", "مقارنه", "قارن", "اقارن", "ابحث", "ابحثي",
        "استكشف", "اكتشف", "فلتر", "filters", "filter", "search", "find", "save", "saved", "compare",
        "comparison", "catalog", "deadline", "funding", "eligibility", "eligible", "documents",
    }
    if tokens & scholarship_terms and tokens & action_terms:
        return True
    if tokens & scholarship_terms and tokens & {"عدد", "count", "many"}:
        return True

    # A discovery query with a meaningful filter (country, major, level, or funding).
    has_scholarship = bool(tokens & scholarship_terms)
    has_filter = bool(tokens & {
        "كندا", "المانيا", "بريطانيا", "امريكا", "تركيا", "فرنسا", "canada", "germany", "united", "kingdom",
        "engineering", "medicine", "computer", "science", "artificial", "intelligence", "data", "bachelor",
        "master", "phd", "full", "partial", "تمويل", "كامل", "هندسه", "طب", "ماجستير", "بكالوريوس",
        "الدوله", "التخصص", "المرحله", "التمويل",
    })
    if has_scholarship and has_filter:
        return True

    # Require a recognizable MASAR feature phrase, not a generic academic term
    # such as GPA, profile, or journey by itself.
    if (tokens & {"ملف", "ملفي", "الملف"}) and (tokens & {"اكاديمي", "اكاديميه"}):
        return True
    if (tokens & {"مطابقه", "مطابقاتي", "الاهليه", "مستوفي"}) and (tokens & {"نتائج", "منح", "منحه", "المنح"}):
        return True
    if (tokens & {"خريطه", "الرحله", "تقدمي", "المحطات"}) and (tokens & {"رحلتي", "منح", "مسار"}):
        return True
    if ("workspace" in tokens or "backup" in tokens) and ("restore" in tokens or "download" in tokens or "masar" in tokens):
        return True
    if ("compare" in tokens or "comparison" in tokens) and ("scholarship" in tokens or "scholarships" in tokens):
        return True
    if ("save" in tokens or "saved" in tokens or "favorite" in tokens or "favorites" in tokens) and ("opportunity" in tokens or "opportunities" in tokens or "scholarship" in tokens or "scholarships" in tokens):
        return True

    # Only recognize onboarding when the product is named explicitly.
    onboarding = ("من وين ابدا في مسار", "كيف ابدا في مسار", "كيف استخدم مسار",
                  "how do i get started with masar", "where should i begin in masar", "how do i use masar")
    return any(phrase in q for phrase in onboarding)


def _is_platform_question(question: str, history: list[dict[str, str]], catalog: list[dict[str, Any]]) -> bool:
    if _has_feature_intent(question) or _has_known_scholarship_name(question, catalog):
        return True

    # Carry the product context only for a short follow-up to a clearly in-scope turn.
    q = _normalize(question)
    followup = any(marker in q for marker in _AR_FOLLOWUP_MARKERS + _EN_FOLLOWUP_MARKERS)
    if followup and len(q.split()) <= 8:
        last_user = next((str(item.get("content", "")) for item in reversed(history or [])
                          if item.get("role") == "user"), "")
        if last_user and (_has_feature_intent(last_user) or _has_known_scholarship_name(last_user, catalog)):
            return True
    # A short scholarship-detail follow-up may refer to a named catalog item in earlier turns.
    if len(q.split()) <= 6 and any(term in q for term in ("موعد", "المستندات", "التمويل", "deadline", "documents", "funding", "requirements")):
        return _has_known_scholarship_name(" ".join(str(x.get("content", "")) for x in (history or [])[-8:]), catalog)
    return False


def _out_of_scope_reply(language: str) -> str:
    if language == "ar":
        return (
            "أنا مساعد **مسار**، ومهمتي مقتصرة على شرح المنصة ومساعدتك في استخدامها: "
            "الملف الأكاديمي، اكتشاف المنح الموجودة في دليل مسار، المطابقة والأهلية، "
            "تفاصيل السجلات، الحفظ والمقارنة، وخريطة الرحلة.\n\n"
            "ما أقدر أجاوب عن الأسئلة العامة أو الموضوعات الخارجية غير المرتبطة بمسار. "
            "اكتب سؤالك عن إحدى خدمات المنصة وسأساعدك."
        )
    return (
        "I’m the **MASAR assistant**. I only help with the platform and its features: "
        "your academic profile, scholarships in MASAR’s catalog, matching and eligibility, "
        "record details, saving and comparison, and the journey map.\n\n"
        "I can’t answer general or external questions unrelated to MASAR. Ask me about a platform feature and I’ll help."
    )


def _unsupported_platform_reply(language: str) -> str:
    if language == "ar":
        return (
            "سؤالك متعلق بمسار، لكن هذه الميزة أو المعلومة غير موثقة في النموذج الأولي الحالي. "
            "ما أريد أعطيك إجابة من عندي. أقدر أساعدك في الملف الأكاديمي، دليل المنح، "
            "نتائج المطابقة، الحفظ والمقارنة، وخريطة الرحلة."
        )
    return (
        "Your question is about MASAR, but this feature or detail is not documented in the current prototype. "
        "I don't want to guess. I can help with the academic profile, scholarship catalog, matching results, "
        "saved items, comparison, and journey map."
    )


def _display(value: Any, unknown: str = "غير مسجل") -> str:
    """Render catalog values cleanly without leaking raw JSON into chat."""
    if value in (None, "", "nan", "None"):
        return unknown
    if isinstance(value, str):
        candidate = value.strip()
        if candidate.startswith("[") or candidate.startswith("{"):
            try:
                value = json.loads(candidate)
            except (TypeError, ValueError):
                pass
    if isinstance(value, (list, tuple, set)):
        items = [str(item).strip() for item in value if str(item).strip()]
        return ", ".join(items) if items else unknown
    if isinstance(value, dict):
        return "، ".join(f"{key}: {val}" for key, val in value.items()) or unknown
    return str(value)


def _find_scholarship(question: str, history: list[dict[str, str]], catalog: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Resolve a named catalog record only from an explicit title or recent context.

    Do not fuzzy-match a broad subject query to a scholarship title: e.g. asking
    for AI scholarships in Canada must not accidentally open a German record
    whose title happens to contain "AI".
    """
    texts = [question]
    texts.extend(str(item.get("content", "")) for item in (history or [])[-8:])
    # Prefer an explicit full name in the current question, then a full name
    # from recent user context for short follow-up questions.
    for record in catalog:
        name = _normalize(record.get("scholarship_name"))
        if name and name in _normalize(question):
            return record
    for item in reversed(texts[1:]):
        normalized_item = _normalize(item)
        for record in catalog:
            name = _normalize(record.get("scholarship_name"))
            if name and name in normalized_item:
                return record
    return None


def _scholarship_answer(question: str, record: dict[str, Any], language: str) -> str:
    q = _normalize(question)
    ar = language == "ar"
    name = _display(record.get("scholarship_name"))
    if any(term in q for term in ("مفتوح", "مفتوحه", "التقديم متاح", "هل المنحه متاحه", "open", "currently accepting", "accepting applications")):
        return (f"لا أستطيع تأكيد أن **{name}** مفتوحة للتقديم. هذا سجل تجريبي وليس اتصالاً مباشراً بالجهة المانحة، وحالة التقديم الحالية غير موثقة في مسار. تحقق من الموقع الرسمي للجهة قبل اتخاذ أي خطوة." if ar
                else f"I can't confirm that **{name}** is currently open for applications. This is a demo record, not a live connection to the provider, and MASAR does not verify its current application status. Check the provider's official website before acting.")

    fields = [
        (("موعد", "اخر موعد", "deadline", "date"), "deadline", "الموعد النهائي" if ar else "Deadline"),
        (("مستند", "وثائق", "اوراق", "documents", "papers"), "required_documents", "المستندات المطلوبة" if ar else "Required documents"),
        (("تغطيه الرسوم", "الرسوم الدراسيه", "tuition", "tuition coverage"), "tuition_coverage", "تغطية الرسوم الدراسية" if ar else "Tuition coverage"),
        (("بدل المعيشه", "المعيشه", "living allowance", "living costs"), "living_allowance", "بدل المعيشة" if ar else "Living allowance"),
        (("رسوم التقديم", "رسوم الطلب", "application fee"), "application_fee", "رسوم التقديم" if ar else "Application fee"),
        (("مده", "مده الدراسه", "duration", "years"), "duration_years", "مدة المنحة بالسنوات" if ar else "Duration (years)"),
        (("اختبار اللغه", "الانجليزيه", "ielts", "toefl", "english test", "language requirement"), "english_test", "اختبار اللغة المطلوب" if ar else "Required language test"),
        (("درجه اللغه", "الحد الادنى للغه", "english score", "minimum language score"), "min_english_score", "الحد الأدنى لدرجة اللغة" if ar else "Minimum language score"),
        (("تمويل", "نوع التمويل", "funding", "funded"), "funding_type", "نوع التمويل" if ar else "Funding type"),
        (("تخصص", "major", "field"), "eligible_majors", "التخصصات المقبولة" if ar else "Eligible majors"),
        (("المؤهل", "درجه علميه", "degree", "qualification"), "eligible_degrees", "المؤهلات المقبولة" if ar else "Accepted qualifications"),
        (("معدل", "gpa", "grade"), "min_gpa", "الحد الأدنى للمعدل" if ar else "Minimum GPA"),
        (("مرحله", "مستوى", "study level"), "study_level", "المرحلة الدراسية" if ar else "Study level"),
        (("دوله", "بلد", "country", "where"), "country", "الدولة" if ar else "Country"),
        (("جامعه", "university"), "university", "الجامعة" if ar else "University"),
    ]
    for keys, field, label in fields:
        if any(key in q for key in keys):
            value = _display(record.get(field), "غير موضح في السجل" if ar else "Not listed in this record")
            caution = "تنبيه: هذا سجل تجريبي وليس فرصة موثقة." if str(record.get("verification_status", "Demo")).casefold() != "verified" else "تحقق من التفاصيل النهائية لدى الجهة المانحة."
            if not ar:
                caution = "Note: this is a demo record, not a verified opportunity." if str(record.get("verification_status", "Demo")).casefold() != "verified" else "Confirm final details with the scholarship provider."
            return f"**{name} · {label}:** {value}\n\n{caution}"

    if ar:
        body = [
            f"هذه أبرز البيانات المسجلة عن **{name}**:",
            f"- الدولة: {_display(record.get('country'))}",
            f"- الجامعة: {_display(record.get('university'))}",
            f"- المرحلة: {_display(record.get('study_level'))}",
            f"- التمويل: {_display(record.get('funding_type'))}",
            f"- الحد الأدنى للمعدل: {_display(record.get('min_gpa'))}",
            f"- الموعد: {_display(record.get('deadline'))}",
            f"- التخصصات: {_display(record.get('eligible_majors'))}",
            f"- المستندات: {_display(record.get('required_documents'))}",
            "\nهذه بيانات تجريبية داخل النموذج الأولي، ويجب التحقق من أي معلومة لدى الجهة الرسمية.",
        ]
    else:
        body = [
            f"Here are the recorded details for **{name}**:",
            f"- Country: {_display(record.get('country'))}",
            f"- University: {_display(record.get('university'))}",
            f"- Study level: {_display(record.get('study_level'))}",
            f"- Funding: {_display(record.get('funding_type'))}",
            f"- Minimum GPA: {_display(record.get('min_gpa'))}",
            f"- Deadline: {_display(record.get('deadline'))}",
            f"- Eligible majors: {_display(record.get('eligible_majors'))}",
            f"- Documents: {_display(record.get('required_documents'))}",
            "\nThese are demo-record values. Verify all details with the official provider.",
        ]
    return "\n".join(body)


def _matching_explanation(match: dict[str, Any], language: str) -> str:
    ar = language == "ar"
    statuses = {
        "Eligible": "مستوفٍ مبدئياً" if ar else "Potentially eligible",
        "Needs Information": "تحتاج معلومات" if ar else "Needs information",
        "Not Eligible": "غير مستوفٍ" if ar else "Not eligible",
    }
    name = _display(match.get("scholarship_name"))
    status = statuses.get(str(match.get("status")), _display(match.get("status")))
    passed = match.get("reasons") or []
    missing = match.get("missing") or []
    failed = match.get("failed") or []
    if ar:
        lines = [f"نتيجة مطابقة **{name}**: **{status}**."]
        if passed:
            lines.append("\n**الشروط المتوافقة:** " + "؛ ".join(str(x) for x in passed))
        if missing:
            lines.append("\n**معلومات تحتاج إلى استكمال أو تحقق:** " + "؛ ".join(str(x) for x in missing))
        if failed:
            lines.append("\n**شروط غير متوافقة:** " + "؛ ".join(str(x) for x in failed))
        lines.append("\nهذه نتيجة آلية أولية بناءً على البيانات المسجلة، وليست قرار قبول.")
    else:
        lines = [f"Match result for **{name}**: **{status}**."]
        if passed:
            lines.append("\n**Recorded checks that appear to match:** " + "; ".join(str(x) for x in passed))
        if missing:
            lines.append("\n**Information that needs completion or verification:** " + "; ".join(str(x) for x in missing))
        if failed:
            lines.append("\n**Recorded requirements that do not match:** " + "; ".join(str(x) for x in failed))
        lines.append("\nThis is a preliminary automated check based on recorded data, not an admission decision.")
    return "\n".join(lines)


def _catalog_search(question: str, catalog: list[dict[str, Any]], language: str) -> str | None:
    q = _normalize(question)
    tokens = _tokens(question)
    scholarship_query = bool(tokens & {"scholarship", "scholarships", "منح", "منحه", "بعثه", "فرص"})
    filter_terms = {
        "canada", "germany", "united", "kingdom", "turkey", "france", "usa", "america",
        "engineering", "medicine", "computer", "science", "artificial", "intelligence", "data",
        "master", "bachelor", "phd", "full", "partial", "funding", "tuition",
        "كندا", "المانيا", "بريطانيا", "امريكا", "تركيا", "فرنسا", "هندسه", "طب",
        "ذكاء", "اصطناعي", "بيانات", "ماجستير", "بكالوريوس", "دكتوراه", "تمويل", "كامل",
    }
    if not tokens or not scholarship_query or not (tokens & filter_terms):
        return None
    searchable = ("scholarship_name", "country", "university", "study_level", "eligible_majors", "description", "funding_type")
    filter_groups = [
        {"canada", "germany", "united", "kingdom", "turkey", "france", "usa", "america", "brazil", "japan",
         "كندا", "المانيا", "بريطانيا", "امريكا", "تركيا", "فرنسا"},
        {"engineering", "medicine", "computer", "science", "artificial", "intelligence", "data", "cybersecurity",
         "هندسه", "طب", "ذكاء", "اصطناعي", "بيانات", "حاسوب", "امن"},
        {"master", "bachelor", "phd", "undergraduate", "postgraduate", "ماجستير", "بكالوريوس", "دكتوراه"},
        {"full", "partial", "funding", "tuition", "مموله", "تمويل", "كامل", "جزئي"},
    ]
    requested_groups = [tokens & group for group in filter_groups if tokens & group]
    scored: list[tuple[float, dict[str, Any]]] = []
    for record in catalog:
        text = " ".join(str(record.get(field) or "") for field in searchable)
        record_tokens = _tokens(text)
        # Treat requested country/major/level/funding terms as filters, not loose hints.
        # A record missing one requested filter must not appear as a false match.
        if requested_groups and not all(record_tokens & requested_terms for requested_terms in requested_groups):
            continue
        matched_filters = sum(bool(record_tokens & requested_terms) for requested_terms in requested_groups)
        filter_score = matched_filters / max(1, len(requested_groups))
        # Character similarity is only a light tie-breaker for names and misspellings.
        sim = SequenceMatcher(None, q, _normalize(text)).ratio()
        score = filter_score * 0.9 + sim * 0.1
        if score >= 0.7:
            scored.append((score, record))
    scored.sort(key=lambda item: item[0], reverse=True)
    if not scored:
        return (
            "لم أجد سجلاً يطابق هذه التصفية في دليل مسار التجريبي الحالي. جرّب تغيير الدولة أو التخصص أو المرحلة، وتذكّر أن الدليل محدود ومصطنع."
            if language == "ar" else
            "I couldn't find a record matching those filters in MASAR's current demo catalog. Try changing the country, major, or study level. The catalog is limited and synthetic."
        )
    top = [record for _, record in scored[:3]]
    if language == "ar":
        lines = [f"وجدت هذه السجلات الأقرب إلى سؤالك في دليل النموذج:"]
        lines.extend(f"- **{_display(x.get('scholarship_name'))}** · {_display(x.get('country'))} · {_display(x.get('study_level'))} · {_display(x.get('funding_type'))}" for x in top)
        lines.append("\nكل النتائج هنا تجريبية وليست منحاً مفتوحة أو موثقة. راجع تفاصيل كل سجل وتحقق من الجهة الرسمية.")
    else:
        lines = ["These are the closest records in the prototype catalog:"]
        lines.extend(f"- **{_display(x.get('scholarship_name'))}** · {_display(x.get('country'))} · {_display(x.get('study_level'))} · {_display(x.get('funding_type'))}" for x in top)
        lines.append("\nAll results are demo records, not verified open scholarships. Review each record and verify it with the official provider.")
    return "\n".join(lines)


def _dynamic_answer(question: str, *, profile: dict[str, Any], matches: list[dict[str, Any]],
                    catalog: list[dict[str, Any]], saved_ids: list[str], compare_ids: list[str],
                    journey_done: dict[str, Any], history: list[dict[str, str]], language: str) -> str | None:
    q = _normalize(question)
    ar = language == "ar"

    # Be explicit about prototype capabilities instead of implying unsupported features.
    if any(term in q for term in ("رفع سيرتي", "رفع المستندات", "رفع ملفات", "ارفع الشهادات", "upload my cv", "upload documents", "file uploads", "upload application files")):
        return ("ميزة رفع ملفات التقديم أو إرسالها من داخل مسار غير متاحة في هذا النموذج الأولي. افتح تفاصيل المنحة لمراجعة قائمة المستندات، ثم جهّز الملفات واتبع تعليمات الجهة المانحة على موقعها الرسمي." if ar
                else "Uploading or submitting application files inside MASAR is not available in this prototype. Open scholarship details to review the document list, then prepare the files and follow the provider's instructions on its official website.")

    if any(term in q for term in ("احذف حسابي", "حذف حساب مسار", "امسح بياناتي في مسار", "delete my account", "delete my masar account")):
        return ("هذه النسخة لا تحتوي على حسابات أو تسجيل دخول؛ لذلك لا يوجد حساب مسار لحذفه. بيانات الملف والمحادثة موجودة في جلسة الاستخدام الحالية، ويمكنك استخدام خيار **مسح ملف الجلسة** في الشريط الجانبي لمسح ملفك من الجلسة الحالية. لا ترفعي بيانات حساسة في هذا النموذج التجريبي." if ar
                else "This prototype has no accounts or sign-in, so there is no MASAR account to delete. Profile data and chat live in the current session. Use **Clear session profile** in the sidebar to clear the profile from the current session. Avoid entering sensitive information in this demo.")

    # Resolve a named scholarship before generic FAQ answers so details are live.
    record = _find_scholarship(question, history, catalog)
    scholarship_detail_terms = ("منحه", "منح", "scholarship", "deadline", "موعد", "مستند", "وثائق", "تمويل", "funding", "تخصص", "major", "جامعه", "university", "معدل", "gpa", "بلد", "دوله")
    if record:
        matched_record = next((item for item in (matches or [])
                               if str(item.get("scholarship_id")) == str(record.get("scholarship_id"))), None)
        match_terms = ("لماذا", "ليش", "سبب", "الاهليه", "مطابقه", "مستوفي", "غير مستوف", "مناسبه لي",
                       "why", "eligible", "eligibility", "match", "status", "my result")
        if matched_record and any(term in q for term in match_terms):
            return _matching_explanation(matched_record, language)
        if any(term in q for term in scholarship_detail_terms) or len(q.split()) <= 5:
            return _scholarship_answer(question, record, language)

    saved_intent = any(term in q for term in ("المحفوظ", "محفوظه", "حفظت", "saved scholarships", "saved items"))
    saved_scholarship_context = any(term in q for term in ("منحه", "منح", "scholarship", "opportunity", "فرصه"))
    if saved_intent and (saved_scholarship_context or "saved scholarships" in q or "saved items" in q):
        saved = [str(x) for x in saved_ids]
        return ((f"لديك **{len(saved)} منحة محفوظة** في هذه الجلسة." if ar else f"You have **{len(saved)} saved scholarships** in this session.") +
                (" افتح صفحة المنح المحفوظة لعرضها." if ar else " Open Saved scholarships to view them."))

    if any(term in q for term in ("مقارنه", "اقارن", "compare")) and any(term in q for term in ("كم", "عدد", "حد", "how many", "limit", "maximum")):
        return (f"اخترت حالياً {len(compare_ids)} منحة للمقارنة. الحد الأقصى هو أربع منح في المرة الواحدة." if ar
                else f"You currently have {len(compare_ids)} scholarships selected for comparison. The limit is four at a time.")

    if any(term in q for term in ("كم عدد المنح", "عدد المنح", "كم منحه", "كم منحة", "how many scholarships", "scholarship count", "number of scholarships")):
        count = len(catalog)
        return (f"يحتوي دليل النسخة التجريبية حالياً على **{count} سجلاً**. هذه السجلات مصطنعة لأغراض العرض والاختبار وليست فرصاً موثقة." if ar
                else f"The current prototype catalog contains **{count} records**. They are synthetic demo entries, not verified opportunities.")

    if any(term in q for term in ("ملفي", "ملفي الاكاديمي", "profile completion", "my profile", "بياناتي الناقصه", "المعلومات الناقصه", "missing information")):
        if not profile:
            return ("لم تنشئ ملفك الأكاديمي بعد. افتح **ملفي الأكاديمي** وابدأ بإدخال المؤهل والمرحلة المستهدفة والتخصص والمعدل الدراسي من 100 ومستوى اللغة والدولة المفضلة." if ar
                    else "Your academic profile has not been created yet. Open **Academic profile** and enter your qualification, target level, major, academic average out of 100, English level, and preferred country.")
        required = [
            ("full_name", "الاسم" if ar else "Name"), ("degree_level", "المؤهل الحالي" if ar else "Current qualification"),
            ("preferred_study_level", "المرحلة المستهدفة" if ar else "Target study level"), ("major", "التخصص" if ar else "Major"),
            ("gpa", "المعدل الدراسي" if ar else "Academic average"),
            ("english_level", "مستوى الإنجليزية" if ar else "English level"), ("target_country", "الدولة المفضلة" if ar else "Preferred country"),
        ]
        missing = [label for key, label in required if profile.get(key) in (None, "")]
        if missing:
            return (("المعلومات التي ما زالت ناقصة في ملفك: " if ar else "These profile details are still missing: ") + "، ".join(missing) + (". أكملها من صفحة الملف الأكاديمي." if ar else ". Complete them on the Academic profile page."))
        return ("ملفك يحتوي على الحقول الأساسية المطلوبة للمطابقة. راجع صحة المعدل من 100 ومتطلبات اللغة." if ar
                else "Your profile contains the core fields used for matching. Review your average out of 100 and language requirements.")

    if any(term in q for term in ("نتائجي", "مطابقاتي", "نتائج المطابقه", "المنح المناسبه لي", "المنح المناسبة لي", "my matches", "matching results", "my results", "eligible for me")):
        if not profile:
            return ("أنشئ ملفك الأكاديمي أولاً حتى يتمكن مسار من فحص شروط المنح مقابل بياناتك." if ar
                    else "Create your academic profile first so MASAR can check scholarship requirements against your details.")
        counts = {"Eligible": 0, "Needs Information": 0, "Not Eligible": 0}
        for item in matches:
            if item.get("status") in counts:
                counts[item["status"]] += 1
        if ar:
            return (f"نتائج المطابقة الحالية: **{counts['Eligible']} مستوفاة مبدئياً**، **{counts['Needs Information']} تحتاج معلومات**، و**{counts['Not Eligible']} غير مستوفاة** من أصل {len(matches)} سجلاً. افتح صفحة المنح المناسبة لي وراجع أسباب كل نتيجة."
                    "\n\nهذه قراءة آلية أولية وليست قرار قبول.")
        return (f"Current matching results: **{counts['Eligible']} potentially eligible**, **{counts['Needs Information']} need information**, and **{counts['Not Eligible']} not eligible** across {len(matches)} records. Open My matches and review the evidence for each result.\n\nThis is a preliminary automated check, not an admission decision.")

    if any(term in q for term in ("تقدمي", "نسبة الرحله", "رحلتي", "ايش تقدمي", "journey progress", "my progress")):
        done_count = sum(bool(value) for value in (journey_done or {}).values())
        pct = round(done_count / 15 * 100)
        return (f"سجلت **{done_count} من 15 مهمة** في خريطة الرحلة، أي نحو **{pct}%** وفق المهام المحفوظة حالياً. افتح صفحة رحلتي لمراجعة المحطات وتحديث المهام." if ar
                else f"You have **{done_count} of 15 journey tasks** marked complete, about **{pct}%** based on the progress currently saved. Open Journey map to review stations and update tasks.")

    if any(term in q for term in ("ماهي المنح المتاحه", "ما هي المنح المتاحه", "ماهي المنح الموجوده", "ما المنح الموجوده", "ما المنح الموجوده في الدليل", "what scholarships are available", "what scholarships are in the catalog", "show all scholarships")):
        if not catalog:
            return ("دليل المنح فارغ حالياً في هذه النسخة." if ar else "The scholarship catalog is currently empty in this build.")
        top = catalog[:5]
        lines = ([f"في دليل مسار الحالي **{len(catalog)} سجلاً تجريبياً**. هذه عينة من أول خمسة سجلات:"] if ar
                 else [f"MASAR's current catalog contains **{len(catalog)} demo records**. Here are up to five:"])
        for item in top:
            lines.append(f"- **{_display(item.get('scholarship_name'))}** · {_display(item.get('country'))} · {_display(item.get('study_level'))}")
        lines.append("هذه سجلات مصطنعة للعرض وليست منحاً حقيقية موثقة. استخدم صفحة استكشاف المنح لتصفية الدليل." if ar else "These are synthetic demo records, not verified real scholarships. Use Discover to filter the catalog.")
        return "\n".join(lines)

    if any(term in q for term in ("ما تطلع لي منح", "ليش ما تطلع لي منح", "ما لقيت اي منحه", "ما ظهرت لي منح", "ما طلعت لي نتائج", "no scholarships match", "not seeing scholarships")):
        if profile and matches:
            counts = {"Eligible": 0, "Needs Information": 0, "Not Eligible": 0}
            for item in matches:
                if item.get("status") in counts:
                    counts[item["status"]] += 1
            return (f"راجعت نتائج جلستك: **{counts['Eligible']} مستوفاة مبدئياً**، **{counts['Needs Information']} تحتاج معلومات**، و**{counts['Not Eligible']} غير مستوفاة** من أصل {len(matches)}. جرّب توسيع فلاتر الدولة والمرحلة والتمويل، وراجع أسباب النتائج التي تحتاج معلومات. تذكّر أن الدليل تجريبي ومحدود." if ar
                    else f"I checked your session: **{counts['Eligible']} potentially eligible**, **{counts['Needs Information']} need information**, and **{counts['Not Eligible']} not eligible** out of {len(matches)}. Broaden country, study-level, and funding filters, and review results that need information. The catalog is limited demo data.")
        return ("لم أجد نتائج مطابقة في بيانات هذه الجلسة. ابدأ بإكمال **الملف الأكاديمي**، ثم وسّع فلاتر الدولة والمرحلة والتمويل في **استكشاف المنح**. عدم ظهور نتيجة هنا لا يعني عدم وجود فرصة مناسبة خارج الدليل التجريبي." if ar
                else "I don't see matching results in this session. Complete your **Academic profile**, then broaden the country, study-level, and funding filters in **Discover scholarships**. No result in this demo catalog does not mean no real opportunity exists.")

    # Search the actual catalog for broad country/major/opportunity questions.
    catalog_result = _catalog_search(question, catalog, language)
    if catalog_result:
        return catalog_result
    return None


def _detect_language(question: str, fallback: str = "ar") -> str:
    """Answer in the language the user typed, falling back to the UI locale."""
    if re.search(r"[\u0621-\u064a]", question or ""):
        return "ar"
    if re.search(r"[A-Za-z]", question or ""):
        return "en"
    return "en" if str(fallback).lower().startswith("en") else "ar"


def ask_masar(question: str, *, profile: dict[str, Any] | None, matches: list[dict[str, Any]],
              catalog: list[dict[str, Any]], history: list[dict[str, str]] | None = None,
              language: str = "ar", saved_ids: list[str] | None = None,
              compare_ids: list[str] | None = None, journey_done: dict[str, Any] | None = None) -> str:
    """Answer only MASAR product questions from local knowledge and live session data."""
    question = str(question or "").strip()
    recent = history or []
    if not question:
        return "اكتب سؤالك عن مسار." if _detect_language(question, language) == "ar" else "Type a question about MASAR."

    lang = _detect_language(question, language)

    # Resolve brief references such as "وماذا عن المستندات؟" using the last user turn.
    combined_question = question
    normalized = _normalize(question)
    followup_markers = _AR_FOLLOWUP_MARKERS + _EN_FOLLOWUP_MARKERS
    if len(normalized.split()) <= 8 and any(marker in normalized for marker in followup_markers):
        previous_user = next((str(item.get("content", "")) for item in reversed(recent)
                              if item.get("role") == "user"), "")
        if previous_user:
            combined_question = previous_user + " " + question

    if not _is_platform_question(question, recent, catalog or []):
        return _out_of_scope_reply(lang)

    dynamic = _dynamic_answer(
        question if combined_question == question else combined_question,
        profile=profile or {}, matches=matches or [], catalog=catalog or [],
        saved_ids=saved_ids or [], compare_ids=compare_ids or [],
        journey_done=journey_done or {}, history=recent, language=lang,
    )
    if dynamic:
        return dynamic

    # Retrieve a known platform answer only after the scope gate has passed.
    faq, score = _faq_match(combined_question)
    if faq and score >= 0.42:
        answer = faq[lang]
        if faq["id"] == "demo":
            answer = answer.replace("40 سجلاً", f"{len(catalog or [])} سجلاً") if lang == "ar" else answer.replace(
                "40 synthetic demo records", f"{len(catalog or [])} synthetic demo records"
            )
        return answer

    return _unsupported_platform_reply(lang)
