import os
import csv
from datetime import datetime

import streamlit as st

from lexicon import (
    LEXICON,
    TRANSPORT_DOMAIN,
    LIGHTING_DOMAIN,
    WASTE_DOMAIN,
)
from fuzzy_core import (
    representative_value,
    quantifier_to_percent,
    plot_membership,
)
from nlp import detect_terms


# -------------------------
# Helper mappings
# -------------------------

def map_term_to_variable(category: str, term: str):
    """
    Map a detected word like 'crowded' or 'dim' to
    (linguistic variable name, lexicon term key).

    Returns (None, None) if the term is not supported.
    """
    if term is None:
        return None, None

    term = term.lower()

    if category == "transport":
        # We only model occupancy for now
        if term in ("crowded", "full"):
            return "occupancy", "high"

    elif category == "lighting":
        if term in ("dim", "dark"):
            return "brightness", "dim"
        if term == "bright":
            return "brightness", "bright"

    elif category == "waste":
        if term in ("irregular", "regular"):
            return "schedule_compliance", term

    return None, None


def map_quantifier_to_percent(quant: str):
    """
    Map words like 'usually', 'sometimes', 'most', 'often'
    to a representative percentage (0–100).

    Falls back to 50% when we don't know.
    """
    if quant is None:
        return None, 50.0

    quant = quant.lower()

    # Treat 'often' as 'usually' for now
    if quant == "often":
        quant_key = "usually"
    else:
        quant_key = quant if quant in LEXICON["quantifiers"] else None

    if quant_key is None:
        return None, 50.0

    q_def = LEXICON["quantifiers"][quant_key]
    return quant_key, quantifier_to_percent(q_def)


def get_domain_for_category(category: str):
    if category == "transport":
        return TRANSPORT_DOMAIN
    if category == "lighting":
        return LIGHTING_DOMAIN
    if category == "waste":
        return WASTE_DOMAIN
    return (0, 100)


def translate_feedback(category: str, text: str):
    """
    Core logic that:
    - detects fuzzy term & quantifier,
    - maps to lexicon,
    - computes representative numeric values,
    - and returns a structured payload.
    """
    detected_term, detected_quant = detect_terms(text, category)
    var_name, lex_term_key = map_term_to_variable(category, detected_term)

    if var_name is None:
        return {
            "ok": False,
            "error": f"Unsupported or missing fuzzy term in text for category '{category}'.",
        }

    domain = get_domain_for_category(category)
    term_def = LEXICON[category][var_name][lex_term_key]
    threshold_value = representative_value(term_def, domain)
    quant_key, freq_percent = map_quantifier_to_percent(detected_quant)

    structured_statement = (
        f"{var_name.replace('_', ' ').capitalize()} ≥ {threshold_value:.0f} "
        f"for ~{freq_percent:.0f}% of relevant cases."
    )

    payload = {
        "ok": True,
        "category": category,
        "raw_text": text,
        "variable": var_name,
        "lexicon_term": lex_term_key,
        "detected_term": detected_term,
        "detected_quantifier": detected_quant,
        "quantifier_key": quant_key,
        "threshold_value": threshold_value,
        "frequency_percent": freq_percent,
        "structured_statement": structured_statement,
        "domain": domain,
        "term_def": term_def,
    }
    return payload


def log_translation(row: dict, file_path: str = "data/logs.csv"):
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    file_exists = os.path.isfile(file_path)

    with open(file_path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


# -------------------------
# Streamlit UI
# -------------------------

st.title("Fuzzy Feedback Translator for Urban Services")
st.write(
    "Translate vague citizen feedback into structured, "
    "measurable requirements using Computing with Words + fuzzy logic."
)

category = st.selectbox("Service category", ["transport", "lighting", "waste"])
text = st.text_area("Describe the issue", height=120)
location = st.text_input("Location (optional)")
time_info = st.text_input("Time / period (optional)")

if st.button("Translate"):
    if not text.strip():
        st.warning("Please type a short description of the issue first.")
    else:
        result = translate_feedback(category, text)

        if not result["ok"]:
            st.error(result["error"])
        else:
            st.subheader("Before → After")

            st.markdown("**Original feedback:**")
            st.write(text)

            st.markdown("**Structured interpretation:**")
            st.write(result["structured_statement"])

            # Extra details / KPIs
            st.markdown("**Details / KPIs**")
            st.write(
                f"- Variable: `{result['variable']}` "
                f"(term: `{result['lexicon_term']}` from word: `{result['detected_term']}`)"
            )
            if result["detected_quantifier"]:
                st.write(
                    f"- Quantifier: `{result['detected_quantifier']}` "
                    f"(≈ {result['frequency_percent']:.0f}% of cases)"
                )
            else:
                st.write(
                    f"- No explicit quantifier found → assumed "
                    f"{result['frequency_percent']:.0f}% of relevant cases."
                )

            # JSON export
            st.markdown("**JSON export**")
            json_payload = {
                "category": result["category"],
                "raw_text": result["raw_text"],
                "location": location or None,
                "time_info": time_info or None,
                "variable": result["variable"],
                "lexicon_term": result["lexicon_term"],
                "detected_term": result["detected_term"],
                "detected_quantifier": result["detected_quantifier"],
                "quantifier_key": result["quantifier_key"],
                "threshold_value": result["threshold_value"],
                "frequency_percent": result["frequency_percent"],
                "structured_statement": result["structured_statement"],
                "timestamp": datetime.now().isoformat(),
            }
            st.json(json_payload)

            # Fuzzy membership plot
            fig = plot_membership(
                result["lexicon_term"], result["term_def"], result["domain"]
            )
            st.pyplot(fig)

            # Log to CSV for your case study
            log_translation(json_payload)
            st.success("Translation logged for your case study (data/logs.csv).")
