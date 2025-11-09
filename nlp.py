# Simple rule-based lexicon for fuzzy terms in each category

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
    text_lower = text.lower()

    # Find all fuzzy terms relevant to this category
    terms = [t for t in FUZZY_TERMS.get(category, []) if t in text_lower]

    # Find first matching quantifier
    quant = next((q for q in FUZZY_QUANTIFIERS if q in text_lower), None)

    # For now, just return the first detected term as the "main" one
    main_term = terms[0] if terms else None

    return main_term, quant, terms
