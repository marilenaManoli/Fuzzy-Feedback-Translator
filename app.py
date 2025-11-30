import os
import csv
from datetime import datetime
from core_mapping import map_term_to_variable

import streamlit as st

from lexicon import (
    LEXICON,
    TRANSPORT_DOMAIN,
    TRANSPORT_PUNCTUALITY_DOMAIN,
    LIGHTING_DOMAIN,
    WASTE_DOMAIN,
    VARIABLE_META,
)
from fuzzy_core import (
    representative_value,
    quantifier_to_percent,
    plot_membership,
    map_term_to_variable, 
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
        if term in ("crowded", "full", "packed", "overcrowded"):
            return "occupancy", "high"
        if term in ("late", "delayed"):
            return "punctuality", "late"
        if term in ("on time", "on-time", "punctual"):
            return "punctuality", "on_time"

    elif category == "lighting":
        if term in ("dim", "dark"):
            return "brightness", "dim"
        if term in ("bright", "too bright"):
            return "brightness", "bright"

    elif category == "waste":
        if term in ("irregular", "unreliable"):
            return "schedule_compliance", "irregular"
        if term in ("regular", "consistent"):
            return "schedule_compliance", "regular"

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


def get_domain(category: str, variable: str):
    """
    Choose domain based on category AND variable.
    This lets us have different numeric scales for transport occupancy vs punctuality.
    """
    if category == "transport":
        if variable == "punctuality":
            return TRANSPORT_PUNCTUALITY_DOMAIN  # minutes of delay
        return TRANSPORT_DOMAIN                 # occupancy (%)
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
    detected_term, detected_quant, all_terms = detect_terms(text, category)
    var_name, lex_term_key = map_term_to_variable(category, detected_term)

    if var_name is None:
        return {
            "ok": False,
            "error": (
                f"Unsupported or missing fuzzy term in text for category '{category}'. "
                "Try using words like 'crowded', 'dim', 'regular', 'late', etc."
            ),
            "raw_text": text,
            "category": category,
        }

    domain = get_domain(category, var_name)
    term_def = LEXICON[category][var_name][lex_term_key]
    threshold_value = representative_value(term_def, domain)
    quant_key, freq_percent = map_quantifier_to_percent(detected_quant)

    # Use VARIABLE_META to add label + unit for clarity
    meta = VARIABLE_META.get((category, var_name), {"label": var_name, "unit": ""})
    label = meta["label"]
    unit = meta["unit"]

    structured_statement = (
        f"{label} ≥ {threshold_value:.0f}{unit if unit else ''} "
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
        "all_detected_terms": all_terms,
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


def elicit_feedback() -> str:
    """Phase 1: Elicitation – get raw natural-language feedback from the user."""
    text = st.text_area("Describe the issue", height=120)
    st.caption(
        "Tip: Use words like 'crowded', 'dim', 'bright', 'regular', 'irregular', "
        "or 'late', and quantifiers like 'sometimes', 'usually', 'most of the time'."
    )
    return text


def linguistic_modeling(category: str, text: str):
    """Phase 2: Linguistic modeling – detect fuzzy terms & quantifiers."""
    return detect_terms(text, category)


def fuzzy_granulation(category: str, term: str):
    """Phase 3: Granulation – map word to a fuzzy set in the lexicon."""
    return map_term_to_variable(category, term)


# -------------------------
# Streamlit UI
# -------------------------

st.title("Fuzzy Feedback Translator for Urban Services")
st.write(
    "This tool helps city officials translate vague citizen feedback about transport, "
    "lighting, and waste services into measurable requirements."
)

category = st.selectbox("Service category", ["transport", "lighting", "waste"])

input_mode = st.radio(
    "How do you want to report the issue?",
    ["Free text", "Guided form"],
)


if input_mode == "Free text":
    text = elicit_feedback()

else:
    # -------------------------
    # GUIDED FORM MODE
    # -------------------------
    subject = st.text_input(
        "What is the service/location?",
        value="The bus at stop B" if category == "transport" else "",
    )

    # Category-specific fuzzy descriptor options
    if category == "transport":
        fuzz_word = st.selectbox(
            "How would you describe the situation?",
            ["crowded", "full", "packed", "overcrowded", "late", "delayed", "on time"],
        )
    elif category == "lighting":
        fuzz_word = st.selectbox(
            "How would you describe the lighting?",
            ["dim", "dark", "bright", "too bright"],
        )
    else:  # waste
        fuzz_word = st.selectbox(
            "How would you describe the waste collection?",
            ["regular", "consistent", "irregular", "unreliable"],
        )

    quant_word = st.selectbox(
        "How often does this happen?",
        ["(no quantifier)", "sometimes", "usually", "most", "often"],
    )

    # Build a simple sentence that matches our lexicon/NLP
    if quant_word == "(no quantifier)":
        text = f"{subject} is {fuzz_word}."
    else:
        text = f"{subject} is {quant_word} {fuzz_word}."

    st.caption(f"Interpreted sentence: _\"{text}\"_")


# Common fields in both modes (for evaluation / context)
#location = st.text_input("Location (optional)")
time_info = st.text_input("Time / period (optional)")


if st.button("Translate"):
    if not text.strip():
        st.warning("Please provide a description of the issue first.")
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

            # Show friendly meaning using VARIABLE_META, now `result` exists
            meta = VARIABLE_META.get((result["category"], result["variable"]), {})
            if meta.get("description"):
                st.write(f"- Meaning: {meta['description']} ({meta.get('unit', '')})")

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
                "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),   # unique row id
                "input_mode": "guided" if input_mode == "Guided form" else "free",
                "category": result["category"],
                "variable": result["variable"],
                "lexicon_term": result["lexicon_term"],
                "detected_term": result["detected_term"],
                "detected_quantifier": result["detected_quantifier"],
                "quantifier_key": result["quantifier_key"],
                "threshold_value": result["threshold_value"],
                "frequency_percent": result["frequency_percent"],
                "structured_statement": result["structured_statement"],
                "raw_text": result["raw_text"],
                #"location": location or None,     
                "time_info": time_info or None,    
                "timestamp": datetime.now().isoformat(),
            }
            st.json(json_payload) 
        

            # Fuzzy membership plot
            fig = plot_membership(
                result["lexicon_term"],
                result["term_def"],
                result["domain"],
                threshold=result["threshold_value"],
            )
            st.pyplot(fig)

            # Log to CSV for case study
            log_translation(json_payload)
            st.success("Translation logged for your case study (data/logs.csv).")

            # Linguistic summary
            st.subheader("Linguistic Summary")
            st.write(
                f"Based on your description, we interpret **{result['detected_term']}** "
                f"as the fuzzy term **{result['lexicon_term']}** for the variable "
                f"**{result['variable'].replace('_', ' ')}**."
            )
            st.write(
                f"This means we aim for **{result['variable'].replace('_', ' ')} "
                f"≥ {result['threshold_value']:.0f}** "
                f"in about **{result['frequency_percent']:.0f}%** of relevant cases."
            )
