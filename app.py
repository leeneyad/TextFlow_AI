import json
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from agent import AgentError, GeminiBackend, run_agent
from exports import result_text

load_dotenv(Path(__file__).with_name(".env"))
key = os.getenv("GEMINI_API_KEY", "").strip()
model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite").strip()

st.set_page_config(page_title="TextFlow AI", page_icon="✦", layout="wide")
state = st.session_state
arabic = state.get("language") == "العربية"


def tr(en, ar):
    return ar if arabic else en


SAMPLES = {
    "English · multi-task": (
        "Correct the grammar, then summarize in one sentence. Extract the original dates.",
        "Sara and her team was developing a text management system in Amman. They completed the initial prototype on January 2, 2027. The system help students summarize documents."),
    "Arabic · extraction": (
        "استخرج الأسماء والتواريخ والأماكن من النص.",
        "شاركت سارة أحمد في ورشة للذكاء الاصطناعي في الجامعة الأردنية في عمّان بتاريخ 2 يناير 2027. حضر الورشة 25 طالباً."),
    "English · classification": (
        "Classify this text.", "A new AI model was introduced to assist developers."),
}
LABELS = {
    "correct": tr("Correct", "تصحيح"), "rewrite": tr("Rewrite", "إعادة الصياغة"),
    "summarize": tr("Summarize", "تلخيص"), "extract": tr("Extract", "استخراج"),
    "classify": tr("Classify", "تصنيف"),
}
FIELDS = {
    "dates": "التواريخ", "names": "الأسماء", "locations": "الأماكن",
    "organizations": "المؤسسات", "keywords": "الكلمات المفتاحية",
    "numbers": "الأرقام", "category": "التصنيف", "reason": "السبب",
}
EMPTY = "Start from scratch"
sample_names = {
    EMPTY: tr(EMPTY, "ابدأ بنص جديد"),
    "English · multi-task": tr("English · multi-task", "إنجليزي · مهام متعددة"),
    "Arabic · extraction": tr("Arabic · extraction", "عربي · استخراج"),
    "English · classification": tr("English · classification", "إنجليزي · تصنيف"),
}
sample_key = tr("example", "example_ar")


def load_example():
    names = {label: name for name, label in sample_names.items()}
    state.sample_name = names[state[sample_key]]
    state.request, state.source = SAMPLES.get(state.sample_name, ("", ""))
    state.pop("result", None)


def clear():
    state[sample_key] = sample_names[EMPTY]
    load_example()


def process(request, source):
    state.pop("result", None)
    if not request.strip() or not source.strip():
        st.warning(tr("Enter a request and source text.", "أدخل التعليمات والنص أولاً."))
        return
    if not key or not model:
        st.warning(tr("Check GEMINI_API_KEY and GEMINI_MODEL in .env.", "تحقق من إعدادات الاتصال في ملف .env"))
        return
    try:
        with st.spinner(tr("Planning and running tasks…", "جارٍ تخطيط المهام وتنفيذها…")):
            backend = GeminiBackend(key, model)
            try:
                answer = run_agent(backend, request, source)
            finally:
                backend.client.close()
        state.result = dict(answer=answer, request=request, source=source, model=model)
    except AgentError as error:
        st.error(tr(str(error), "تعذر التحقق من النتيجة. وضّح ترتيب المهام ثم أعد المحاولة."))
    except Exception as error:
        code = getattr(error, "code", None)
        if code == 429:
            st.error(tr("API limit reached. Check your quota before retrying.", "بلغت حد الاستخدام. تحقق من حصتك قبل المحاولة."))
        elif code in (401, 403):
            st.error(tr("Check your API key and model permissions.", "تحقق من المفتاح وصلاحيات النموذج."))
        elif code == 404:
            st.error(tr("Check GEMINI_MODEL in .env.", "تحقق من اسم النموذج في ملف .env"))
        elif code in (500, 502, 503, 504):
            st.error(tr("Gemini is temporarily unavailable. Try again later.", "خدمة جيميني غير متاحة مؤقتاً. حاول لاحقاً."))
        else:
            st.error(tr("Request failed. Check your connection.", "تعذر تنفيذ الطلب. تحقق من الاتصال."))


def show_results(record):
    data = record["answer"]
    if data["clarification"]:
        st.caption(tr("Please clarify your request", "يرجى توضيح الطلب"))
        st.text(data["clarification"])
        return
    st.caption(f'{len(data["steps"])} {tr("operations", "مهام")}   ·   {data["seconds"]:.2f} {tr("seconds", "ثانية")}')
    if any(t in data["tasks"] for t in ("correct", "summarize", "rewrite")):
        st.markdown(tr("**Final text**", "**النص النهائي**"))
        st.code(data["final_text"], language=None, wrap_lines=True)
        st.caption(tr("Use the copy icon on the text to copy it.", "استخدم رمز النسخ بجانب النص لنسخه."))
    for step in data["steps"]:
        value = step["result"]
        if step["task"] == "extract":
            st.markdown(tr("**Extracted information**", "**المعلومات المستخرجة**"))
            rows = [
                {tr("Field", "الحقل"): tr(field.capitalize(), FIELDS[field]),
                 tr("Values", "القيم"): tr(", ", "، ").join(items)}
                for field, items in value.items() if items
            ]
            if rows:
                st.dataframe(rows, hide_index=True, width="stretch")
            else:
                st.text(tr("No matching information found.", "لم يتم العثور على معلومات مطابقة."))
        elif step["task"] == "classify":
            st.markdown(tr("**Classification**", "**التصنيف**"))
            st.text(value["category"])
            st.text(value["reason"])
    st.caption(tr("Execution details", "تفاصيل التنفيذ"))
    for i, step in enumerate(data["steps"], 1):
        value = step["result"]
        label = f'{i:02}  ·  {LABELS[step["task"]]}  ·  {step["seconds"]:.2f} s'
        with st.expander(label):
            origin = step.get("input_step")
            st.caption(tr(f"Input from step {origin}", f"المدخل من الخطوة {origin}") if origin
                       else tr("Input from original document", "المدخل من النص الأصلي"))
            if isinstance(value, dict):
                st.json(value)
            else:
                st.text(value)
    payload = {"model": record["model"], "request": record["request"], **data}
    txt, js = st.columns(2)
    txt.download_button(tr("Download TXT", "تنزيل TXT"), result_text(data),
                        "textflow_result.txt", "text/plain", use_container_width=True)
    js.download_button(tr("Download JSON", "تنزيل JSON"), json.dumps(payload, ensure_ascii=False, indent=2),
                       "textflow_result.json", "application/json", use_container_width=True)


direction = tr("ltr", "rtl")
st.markdown("""<style>
.block-container {max-width:1180px;padding-top:3.6rem;padding-bottom:2rem}
[data-testid="stMainBlockContainer"] {direction:DIRECTION;font-family:system-ui,sans-serif}
h1 {font-size:2.3rem;color:#103833;letter-spacing:-.045em}
h3 {color:#135f55;font-size:1.3rem}
.stButton button,.stDownloadButton button {border-radius:7px;min-height:2.7rem}
textarea,[data-testid="stText"],[data-testid="stCode"] pre {line-height:1.75!important;unicode-bidi:plaintext;text-align:start}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] * {
    color:#36554f!important;opacity:1!important
}
[data-testid="stMainBlockContainer"] h3 {direction:DIRECTION;text-align:start;width:100%}
.trace {list-style:none;padding:0!important;margin:0!important}
.trace li {display:flex;align-items:center;gap:.75rem;padding:.55rem 0;margin:0}
.trace b {color:white;background:#076b60;border-radius:5px;padding:.23rem .44rem;font-size:.9rem}
.trace span {margin-inline-start:auto;color:#36554f;font-size:.9rem}
.trace li+li {border-top:1px solid #d7e5df}
div[data-testid="stVerticalBlockBorderWrapper"] {background:white}
.block-container hr {border-color:#bdd4ce!important;margin:.12rem 0!important}
@media(max-width:640px){.block-container{padding:3.7rem 1.1rem 2rem}}
</style>""".replace("DIRECTION", direction), unsafe_allow_html=True)

brand, language = st.columns([3, 1], vertical_alignment="center")
brand.title("TextFlow AI")
language.radio("Interface language / لغة الواجهة", ["English", "العربية"],
               key="language", horizontal=True, label_visibility="collapsed")
st.divider()
left, right = st.columns([1.1, 1], gap="large")
with left:
    st.subheader(tr("Your document", "مستندك"))
    if sample_key not in state:
        state[sample_key] = sample_names[state.get("sample_name", EMPTY)]
    st.selectbox(tr("Load example", "تحميل مثال"), list(sample_names.values()),
                 key=sample_key, on_change=load_example)
    request = st.text_area(tr("What should the agent do?", "ما الذي تريد تنفيذه؟"), key="request",
                           max_chars=2000, height=92, placeholder=tr("Correct the grammar, then summarize.", "صحح النص ثم لخصه."))
    source = st.text_area(tr("Source text", "النص الأصلي"), key="source", max_chars=24000,
                          height=218, placeholder=tr("Paste Arabic or English text here…", "ألصق نصاً بالعربية أو الإنجليزية هنا…"))
    run, reset = st.columns([3, 1])
    reset.button(tr("Clear", "مسح"), on_click=clear, use_container_width=True)
    if run.button(tr("Run agent", "تنفيذ"), type="primary", use_container_width=True):
        process(request, source)
    st.caption(tr("Text is sent to Google. Avoid confidential content.", "يُرسل النص إلى جوجل. تجنب المعلومات السرية."))
with right:
    st.subheader(tr("Results", "النتائج"))
    record = state.get("result")
    if not record:
        with st.container(border=True):
            st.markdown(tr("**Try a sequence of tasks**", "**جرّب سلسلة من المهام**"))
            st.write(tr("Correct the grammar, summarize the text, then extract dates from the original.",
                        "صحح الأخطاء ثم لخص النص واستخرج التواريخ من النص الأصلي."))
            st.divider()
            original = tr("Original text", "النص الأصلي")
            corrected = tr("From step 1", "من الخطوة الأولى")
            st.markdown(f"""<ol class="trace" dir="{direction}">
                <li><b>01</b><strong>{LABELS['correct']}</strong><span>{original}</span></li>
                <li><b>02</b><strong>{LABELS['summarize']}</strong><span>{corrected}</span></li>
                <li><b>03</b><strong>{LABELS['extract']}</strong><span>{original}</span></li>
            </ol>""", unsafe_allow_html=True)
            st.caption(tr("You can also classify or rewrite a document.", "يمكنك أيضاً تصنيف المستند أو إعادة صياغته."))
    elif (request, source, model) != (record["request"], record["source"], record["model"]):
        st.warning(tr("Inputs changed. Run again for updated results.", "تغيرت المدخلات. أعد التنفيذ لتحديث النتائج."))
    else:
        show_results(record)
    st.caption(f"MEU   ·   {model}")
