FUZZY_TERMS = {
    "transport": ["crowded", "full", "fast", "slow"],
    "lighting": ["dim", "dark", "bright"],
    "waste": ["irregular", "regular"]
}

FUZZY_QUANTIFIERS = ["sometimes", "usually", "often", "most"]

def detect_category(user_category):
    return user_category  # already from dropdown

def detect_terms(text, category):
    text_lower = text.lower()
    found_term = None
    for term in FUZZY_TERMS.get(category, []):
        if term in text_lower:
            found_term = term
            break

    found_quant = None
    for q in FUZZY_QUANTIFIERS:
        if q in text_lower:
            found_quant = q
            break

    return found_term, found_quant

