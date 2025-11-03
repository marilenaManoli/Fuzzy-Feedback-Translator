# Fuzzy Feedback Translator

**Goal:** Convert vague citizen feedback (like “Buses are usually crowded”)  
into measurable, structured statements using **Computing with Words (CWW)** and **Fuzzy Logic**.

## Example

> Input: “Buses are usually crowded during rush hour.”  
> Output: “Occupancy ≥ 85% for ~80% of rush-hour trips.”

## Tech Stack
- Streamlit (UI)
- Python (NLP + fuzzy logic)
- Matplotlib (visualization)

## Run Locally
```bash
pip install -r requirements.txt
streamlit run app.py
