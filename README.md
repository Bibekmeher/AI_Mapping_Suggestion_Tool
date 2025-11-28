# SAP CPI AI Message Mapping Suggestion — Python (Streamlit)

## Description
Single-file Streamlit UI + Python backend (split into modules) that:
- Accepts Source and Target payloads (XML or JSON)
- Extracts field paths and example values
- Produces similarity-based mapping suggestions
- Optionally refines suggestions using OpenAI (if OPENAI_API_KEY set)
- Exports mapping suggestions as JSON

## Requirements
- Python 3.10+
- An optional OpenAI API key (set environment variable OPENAI_API_KEY) to enable refinement.

## Install
```bash
python -m venv venv
# on unix / mac
source venv/bin/activate
# on windows
# venv\Scripts\activate

pip install -r requirements.txt
