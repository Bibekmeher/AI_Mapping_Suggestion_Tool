import streamlit as st
import xmltodict
import json
import requests
import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

MODEL = "gemini-1.5-flash"

API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

# def ai_suggest_mapping(src_fields, tgt_fields):
#     prompt = f"""
# You are an SAP CPI Integration Expert.
# Suggest the best possible field mappings.

# Source Fields:
# {src_fields}

# Target Fields:
# {tgt_fields}

# Return STRICT JSON:
# [
#   {{"source":"...", "target":"...", "confidence":0-100, "reason":"..."}}
# ]
# """

#     payload = {
#         "contents": [
#             {"parts": [{"text": prompt}]}
#         ]
#     }

#     response = requests.post(
#         API_URL,
#         params={"key": GEMINI_API_KEY},
#         json=payload
#     )

#     try:
#         text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
#         return json.loads(text)
#     except:
#         return [{"error": "AI parsing failed", "raw": response.text}]
def ai_suggest_mapping(src_fields, tgt_fields):
    prompt = f"""
You are an SAP CPI Integration & Message Mapping Expert with many years of experience.
Your job is to analyze source and target fields and propose the BEST possible field mappings.

You MUST follow these rules while generating mapping suggestions:

====================================================================
### 🔹 GENERAL INSTRUCTIONS
====================================================================
1. Think like an SAP CPI / Integration Suite message-mapping designer.
2. Suggest only logical / meaningful mappings.
3. Use SAP-standard mapping / palette functions when needed.
4. If there is no suitable source field, explicitly indicate "No direct mapping".
5. If transformation is needed (concat, date formatting, math, context handling, etc.), specify it clearly.
6. Provide a confidence score (0–100).
7. Output must be ONLY valid JSON (no extra text, no code fences).

====================================================================
### 🔹 AVAILABLE CPI PALETTE / MAPPING FUNCTIONS  
====================================================================

**Text / String Functions**
- concat(a, b, c…)
- substring(text, start, length)
- trim(text)
- toUpperCase(text)
- toLowerCase(text)
- replaceString(text, search, replace)
- length(text)
- startsWith(text, prefix)
- endsWith(text, suffix)
- indexOf(text, value)
- lastIndexOf(text, value)
- compare(a, b)
- equals(a, b)

**Numeric / Arithmetic Functions**
- add(a, b), subtract(a, b)
- multiply(a, b), divide(a, b)
- abs(), ceil(), floor(), round()
- power(), sqrt()
- sum(), avg(), count(), min(), max()

**Date / Time Functions**
- currentDate()
- formatDate(date, format)
- dateTrans()
- dateBefore(date1, date2), dateAfter(date1, date2)
- date_diff(), datePart()
- addDays(date, n), addMonths(date, n)
- day_in_month(), day_in_week(), day_in_year()

**Context & Structural / Node Functions**
- useOneAsMany
- removeContexts
- collapseContexts
- splitByValue
- exists()
- replaceValue()
- createIf()
- mapWithDefault()
- sort(), sortByKey()

**Value / Code-List Mapping**
- value-mapping artifacts
- fix-values
(Example: map "PC" → "PIECE")

**Advanced / Custom Mapping**
- Groovy script-based mapping
- UDFs (User Defined Functions)
- Custom logic for loops, conditional structures, and complex transformations

====================================================================
### 🔹 BEST PRACTICES
====================================================================
✔ Concatenate names using concat().  
✔ Clean strings using trim(), toUpperCase()/toLowerCase().  
✔ Convert dates using formatDate/dateTrans.  
✔ Use arithmetic functions to compute totals/amounts.  
✔ For arrays: use useOneAsMany, removeContexts, splitByValue, sortByKey.  
✔ For code list mapping: use value-mapping or fix-values.  
✔ If no mapping is possible, return a safe default or "No direct mapping".  
✔ Preserve context integrity for repeating nodes.  
✔ Keep the mapping simple and maintainable.

====================================================================
### 🔹 INPUT
Source Fields:
{src_fields}

Target Fields:
{tgt_fields}

====================================================================
### 🔹 OUTPUT FORMAT
Return STRICTLY and ONLY a JSON array:

[
  {{
    "source": "SourceFieldName or expression",
    "target": "TargetFieldName",
    "confidence": 0-100,
    "reason": "Why this mapping is chosen",
    "operation": "CPI mapping functions used or 'None'"
  }}
]

If no mapping exists for a target field:

{{
  "source": "",
  "target": "TargetFieldName",
  "confidence": 0,
  "reason": "No suitable source field found",
  "operation": "None"
}}

====================================================================
🚨 IMPORTANT RULES  
- NO explanation outside JSON  
- NO comments  
- NO code fences  
- ONLY JSON array as final output  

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
        return list(set(fields))
    except:
        return []

st.title("🔮 AI Mapping Suggestion Tool (Gemini API)")

st.write("Upload Source & Target XML/JSON and get SAP CPI field mapping suggestions.")

src_file = st.file_uploader("Upload Source XML/JSON", type=["xml", "json"])
tgt_file = st.file_uploader("Upload Target XML/JSON", type=["xml", "json"])

if src_file and tgt_file:

    src_text = src_file.read().decode("utf-8")
    tgt_text = tgt_file.read().decode("utf-8")

    with st.spinner("Extracting fields..."):
        if src_file.name.endswith(".xml"):
            src_fields = extract_fields_from_xml(src_text)
        else:
            src_fields = list(json.loads(src_text).keys())

        if tgt_file.name.endswith(".xml"):
            tgt_fields = extract_fields_from_xml(tgt_text)
        else:
            tgt_fields = list(json.loads(tgt_text).keys())

    st.subheader("📌 Source Fields")
    st.code("\n".join(src_fields))

    st.subheader("📌 Target Fields")
    st.code("\n".join(tgt_fields))

    if st.button("🚀 Generate Mapping"):
        with st.spinner("AI is generating..."):
            suggestions = ai_suggest_mapping(src_fields, tgt_fields)

        st.subheader("🔁 Mapping Output")
        st.json(suggestions)

        st.success("✔ Done!")
