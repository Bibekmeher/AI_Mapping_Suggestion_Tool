import streamlit as st
import xmltodict
import json
import os
import google.generativeai as genai
from dotenv import load_dotenv
import pandas as pd
from io import BytesIO
from openpyxl import Workbook

# ================================
# Load API Key
# ================================
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    st.error("❌ GEMINI_API_KEY is missing in .env file!")
    st.stop()

genai.configure(api_key=GEMINI_API_KEY)
MODEL = "models/gemini-2.5-pro"

# ================================
# AI Mapping Suggestion Function
# ================================
def ai_suggest_mapping(src_fields, tgt_fields):
    prompt = f"""
You are an SAP CPI Integration & Message Mapping Expert with many years of experience.
Your job is to analyze source and target fields and propose the BEST possible field mappings.

You MUST follow these rules while generating mapping suggestions:

====================================================================
### 🔹 GENERAL INSTRUCTIONS
====================================================================
1. Think like an SAP CPI message-mapping designer.
2. Suggest only logical / meaningful mappings.
3. Use SAP-standard mapping / palette functions when needed.
4. If there is no suitable source field, explicitly indicate "No direct mapping".
5. If transformation is needed (concat, date formatting, math, context handling, etc.), specify it clearly.
6. Provide a confidence score (0–100).
7. Output must be ONLY valid JSON (no extra text).

====================================================================
### 🔹 AVAILABLE CPI PALETTE / MAPPING FUNCTIONS  
====================================================================

Text Functions:
- concat(), substring(), trim(), replaceString(), toUpperCase(), toLowerCase(), length()

Numeric Functions:
- add(), subtract(), multiply(), divide(), round(), abs(), min(), max(), avg()

Date Functions:
- currentDate(), formatDate(), dateTrans(), addDays(), addMonths(), date_diff()

Context / Node Functions:
- useOneAsMany, removeContexts, collapseContexts, splitByValue, exists()

Value Mapping / Fix Values:
- Value Mapping Artifact
- Fixed value mapping (like "PC" → "PIECE")

Advanced:
- Groovy script mapping
- UDFs
- Conditional logic

====================================================================
### 🔹 INPUT
Source Fields:
{src_fields}

Target Fields:
{tgt_fields}

====================================================================
### 🔹 OUTPUT FORMAT (STRICT)
[
  {{
    "source": "SourceFieldName or expression",
    "target": "TargetFieldName",
    "confidence": 0-100,
    "reason": "Why this mapping is chosen",
    "operation": "CPI mapping functions used or 'None'"
  }}
]
"""

    try:
        model = genai.GenerativeModel(MODEL)
        response = model.generate_content(prompt)
        ai_text = response.text.strip()

        if ai_text.startswith("```"):
            ai_text = ai_text.split("```")[1].replace("json", "").strip()

        return json.loads(ai_text)

    except Exception as e:
        return [{"error": str(e), "raw": ai_text if 'ai_text' in locals() else ""}]


# ================================
# XML Field Extractor
# ================================
def extract_fields_from_xml(xml_text):
    try:
        data = xmltodict.parse(xml_text)
        fields = []

        def walk(obj, path=""):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    walk(v, f"{path}/{k}")
            elif isinstance(obj, list):
                for item in obj:
                    walk(item, path)
            else:
                fields.append(path)

        walk(data)
        return sorted(list(set(fields)))
    except:
        return []

# ================================
# XLSX DOWNLOAD FUNCTION
# ================================
def download_xlsx(df):
    wb = Workbook()
    ws = wb.active
    ws.title = "Mapping"

    # Write header
    ws.append(list(df.columns))

    # Write rows
    for _, row in df.iterrows():
        ws.append(list(row.values))

    # Save to buffer
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


# ================================
# STREAMLIT UI
# ================================
st.set_page_config(
    page_title="AI Mapping Suggestion Tool",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🔮 AI Message Mapping Suggestion Tool")

col1, col2 = st.columns(2)

with col1:
    src_file = st.file_uploader("📤 Upload Source XML/JSON", type=["xml", "json"])
with col2:
    tgt_file = st.file_uploader("📥 Upload Target XML/JSON", type=["xml", "json"])

if src_file and tgt_file:

    src_text = src_file.read().decode("utf-8")
    tgt_text = tgt_file.read().decode("utf-8")

    with st.spinner("🔍 Extracting fields..."):
        if src_file.name.endswith(".xml"):
            src_fields = extract_fields_from_xml(src_text)
        else:
            src_fields = list(json.loads(src_text).keys())

        if tgt_file.name.endswith(".xml"):
            tgt_fields = extract_fields_from_xml(tgt_text)
        else:
            tgt_fields = list(json.loads(tgt_text).keys())

    col1, col2 = st.columns(2)
    with col1:
        st.subheader(f"📌 Source Fields ({len(src_fields)})")
        st.code("\n".join(src_fields), line_numbers=True)

    with col2:
        st.subheader(f"📌 Target Fields ({len(tgt_fields)})")
        st.code("\n".join(tgt_fields), line_numbers=True)

    st.markdown("---")

    if st.button("🚀 Generate Mapping Suggestions"):

        with st.spinner("🤖 generating mappings..."):
            suggestions = ai_suggest_mapping(src_fields, tgt_fields)

        # Convert to editable table
        table_data = []
        for s in suggestions:
            table_data.append({
                "Source Field": s.get("source", ""),
                "Target Field": s.get("target", ""),
                "Confidence": s.get("confidence", ""),
                "Reason": s.get("reason", ""),
                "Operation": s.get("operation", "Direct Mapping")
            })

        df = pd.DataFrame(table_data)

        st.subheader("🗄 Mapping Table (Editable)")
        edited_df = st.data_editor(df, num_rows="dynamic", use_container_width=True)

        st.success("✔ Mapping generated successfully!")

        with st.expander("🔁 Original AI Suggestions JSON", expanded=False):
            st.json(suggestions)

        # DOWNLOAD XLSX SECTION
        st.markdown("### 📥 Download Mapping Table")
        xlsx_data = download_xlsx(edited_df)

        st.download_button(
            label="⬇ Download as XLSX",
            data=xlsx_data,
            file_name="mapping_table.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
