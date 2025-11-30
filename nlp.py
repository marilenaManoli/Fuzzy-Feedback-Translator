import re

# Simple rule-based lexicon for fuzzy terms in each category

def normalize_text(text: str) -> str:
    """
    Lowercase and normalize whitespace to make matching more robust.
    """
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


FUZZY_TERMS = {
    "transport": [
        # occupancy
        "crowded", "full", "packed", "overcrowded",
        # punctuality
        "late", "delayed", "on time", "on-time", "punctual",
    ],
    "lighting": [
        "dim", "dark", "bright", "too bright",
    ],
    "waste": [
        "irregular", "regular", "unreliable", "consistent",
    ],
}

FUZZY_QUANTIFIERS = ["sometimes", "usually", "often", "most"]


def detect_category(user_category: str) -> str:
    """
    Currently the category is chosen explicitly in the UI,
    so this is just a passthrough. Kept for future extensibility.
    """
    return user_category


def detect_terms(text: str, category: str):
    """
    Detect fuzzy terms and quantifiers in the given text
    for the selected category.

    Returns:
        main_term: str | None
        quantifier: str | None
        all_terms: list[str]  (all fuzzy words found in the text)
    """
    text_norm = normalize_text(text)

    # multi-word terms first (e.g., "on time", "too bright")
    terms_config = FUZZY_TERMS.get(category, [])
    multi = [t for t in terms_config if " " in t]
    single = [t for t in terms_config if " " not in t]

    terms = []

    # check multi-word terms as phrases
    for t in multi:
        if t in text_norm:
            terms.append(t)

    # then check single words using simple word-boundary regex
    for t in single:
        pattern = r"\b" + re.escape(t) + r"\b"
        if re.search(pattern, text_norm):
            terms.append(t)

    # quantifier as before, but on normalized text
    quant = next((q for q in FUZZY_QUANTIFIERS if q in text_norm), None)

    main_term = terms[0] if terms else None
    return main_term, quant, terms
