import streamlit as st
import requests
import os
import re
from dotenv import load_dotenv

# Optional extraction libraries
try:
    import pdfplumber
except Exception:
    pdfplumber = None
try:
    from PIL import Image
except Exception:
    Image = None
try:
    import pytesseract
except Exception:
    pytesseract = None

# Load environment variables
load_dotenv()
API_BASE = os.getenv("FLASK_API_BASE", "http://localhost:8080")

# Streamlit Page Config
st.set_page_config(page_title="Research Proposal Analyzer", layout="wide")
st.title("📑 Research Proposal Analyzer — Gemini 2.5 Flash")

# Form input
with st.form("input_form"):
    title = st.text_input("Proposal Title")
    uploaded_file = st.file_uploader("Upload a PDF or image (optional)", type=["pdf", "png", "jpg", "jpeg"])
    proposal_text = st.text_area("Or paste full proposal text here", height=250)
    submitted = st.form_submit_button("Analyze")

# File extraction functions
def extract_text_from_pdf(file_bytes):
    if not pdfplumber:
        return None, "❌ pdfplumber not installed."
    import io
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        pages = [p.extract_text() or "" for p in pdf.pages]
    return "\n".join(pages), None

def extract_text_from_image(file_bytes):
    if not pytesseract or not Image:
        return None, "❌ pytesseract or Pillow not installed."
    import io
    img = Image.open(io.BytesIO(file_bytes))
    return pytesseract.image_to_string(img), None

# Main logic
if submitted:
    final_text, error = "", None

    if uploaded_file is not None:
        file_bytes = uploaded_file.read()
        if uploaded_file.type == "application/pdf":
            final_text, error = extract_text_from_pdf(file_bytes)
        else:
            final_text, error = extract_text_from_image(file_bytes)
        if error:
            st.error(error)
    else:
        final_text = proposal_text

    if not final_text.strip():
        st.error("⚠️ No proposal text found. Upload a file or paste text.")
    else:
        st.subheader("📄 Extracted / Input Text Preview")
        st.text_area("Preview", value=final_text, height=200)

        with st.spinner("Sending to LLM (via Flask API)..."):
            try:
                r = requests.post(
                    f"{API_BASE}/analyze",
                    json={"title": title, "proposal": final_text},
                    timeout=120
                )
                r.raise_for_status()
                data = r.json()
                analysis = data.get("analysis", "")

                # ---- Flexible parsing ----
                st.header("LLM Analysis")
                st.markdown("---")

                sections = {"SUMMARY": "", "STRENGTHS": "", "WEAKNESSES": "", "SUGGESTIONS": ""}
                current_section = None

                for line in analysis.splitlines():
                    line_stripped = line.strip().rstrip(":").upper()
                    if any(re.fullmatch(sec, line_stripped) for sec in sections.keys()):
                        current_section = line_stripped
                    elif current_section:
                        sections[current_section] += line + "\n"

                # ---- Display with colors ----
                if sections["SUMMARY"].strip():
                    st.markdown("### 📄 Summary")
                    st.markdown(f"<div style='background-color:#f0f8ff; padding:10px; border-radius:5px;'>{sections['SUMMARY'].strip()}</div>", unsafe_allow_html=True)

                if sections["STRENGTHS"].strip():
                    st.markdown("### ✅ Strengths")
                    st.markdown(f"<div style='background-color:#e6ffe6; padding:10px; border-radius:5px;'>{sections['STRENGTHS'].strip()}</div>", unsafe_allow_html=True)

                if sections["WEAKNESSES"].strip():
                    st.markdown("### ⚠️ Weaknesses")
                    st.markdown(f"<div style='background-color:#fff0f0; padding:10px; border-radius:5px;'>{sections['WEAKNESSES'].strip()}</div>", unsafe_allow_html=True)

                if sections["SUGGESTIONS"].strip():
                    st.markdown("### 💡 Suggestions")
                    st.markdown(f"<div style='background-color:#fffbe6; padding:10px; border-radius:5px;'>{sections['SUGGESTIONS'].strip()}</div>", unsafe_allow_html=True)

            except requests.exceptions.RequestException as e:
                st.error(f"Request error: {e}")
