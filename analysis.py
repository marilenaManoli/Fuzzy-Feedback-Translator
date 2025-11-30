import csv
from collections import Counter, defaultdict
from typing import List, Dict, Any, Optional, Tuple

from lexicon import LEXICON
from nlp import FUZZY_TERMS

try:
    # Prefer pure core logic without Streamlit
    from fuzzy_core import map_term_to_variable
except ImportError:
    from app import map_term_to_variable  # type: ignore


LOG_PATH = "data/logs.csv"
CLEAN_LOG_PATH = "data/logs_clean.csv"
GOLD_PATH = "data/gold.csv"


# -------------------------
# 0) Read logs.csv (supports OLD + NEW schema)
# -------------------------


def read_logs_csv(path: str) -> List[Dict[str, Any]]:
    """
    Read logs.csv which currently has NO header row.

    We support TWO schemas:

    1) OLD schema (12 columns):
       0: category
       1: text
       2: location
       3: time
       4: variable
       5: lexicon_term
       6: detected_term
       7: detected_quantifier
       8: threshold_value
       9: frequency_percent
       10: explanation
       11: timestamp

    2) NEW schema (14 columns):
       0: id
       1: mode (free/guided)
       2: category
       3: variable
       4: ling_value   (e.g. 'high', 'dim', 'late')
       5: term         (e.g. 'crowded', 'dim', 'late')
       6: quant_raw
       7: quant_norm
       8: threshold_value
       9: frequency_percent
       10: explanation (summary)
       11: text        (raw user text)
       12: time
       13: timestamp
    """
    rows: List[Dict[str, Any]] = []
    try:
        with open(path, newline="") as f:
            reader = csv.reader(f)
            for raw in reader:
                # Skip completely empty lines
                if not raw or all(not (c or "").strip() for c in raw):
                    continue

                # --- OLD FORMAT: category at index 0 ---
                first = (raw[0] or "").strip().lower()
                if first in LEXICON.keys():
                    raw = list(raw) + [""] * (12 - len(raw))  # pad if needed

                    row = {
                        "category": (raw[0] or "").strip(),
                        "text": (raw[1] or "").strip(),
                        "location": (raw[2] or "").strip(),
                        "time": (raw[3] or "").strip(),
                        "variable": (raw[4] or "").strip(),
                        "lexicon_term": (raw[5] or "").strip(),
                        "detected_term": (raw[6] or "").strip(),
                        "detected_quantifier": (raw[7] or "").strip(),
                        "threshold_value": (raw[8] or "").strip(),
                        "frequency_percent": (raw[9] or "").strip(),
                        "explanation": (raw[10] or "").strip(),
                        "timestamp": (raw[11] or "").strip(),
                    }
                    rows.append(row)
                    continue

                # --- NEW FORMAT: id at 0, category at 2 ---
                if len(raw) >= 3:
                    cat = (raw[2] or "").strip().lower()
                else:
                    cat = ""

                if len(raw) >= 13 and cat in LEXICON.keys():
                    raw = list(raw) + [""] * (14 - len(raw))  # pad if needed

                    row = {
                        "category": (raw[2] or "").strip(),
                        "text": (raw[11] or "").strip(),  # raw_text
                        "location": "",  # not stored separately in new schema
                        "time": (raw[12] or "").strip(),
                        "variable": (raw[3] or "").strip(),
                        "lexicon_term": (raw[4] or "").strip(),      # ling_value
                        "detected_term": (raw[5] or "").strip(),      # term
                        "detected_quantifier": (raw[6] or "").strip(),  # raw quantifier
                        "threshold_value": (raw[8] or "").strip(),
                        "frequency_percent": (raw[9] or "").strip(),
                        "explanation": (raw[10] or "").strip(),
                        "timestamp": (raw[13] or "").strip(),
                    }
                    rows.append(row)
                    continue

                # If neither format matches, we silently ignore the row
                # (or you can uncomment this for debugging)
                # print("Unrecognised log row:", raw)

    except FileNotFoundError:
        print(f"No file found at {path}")
    return rows


# Generic CSV reader (for gold.csv, which *does* have a header)
def read_csv_dicts(path: str) -> List[Dict[str, Any]]:
    try:
        with open(path, newline="") as f:
            reader = csv.DictReader(f)
            return list(reader)
    except FileNotFoundError:
        print(f"No file found at {path}")
        return []


def write_csv_dicts(path: str, rows: List[Dict[str, Any]]) -> None:
    if not rows:
        open(path, "w").close()
        return
    fieldnames = sorted({k for row in rows for k in row.keys()})
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)


def to_float(x: Any) -> Optional[float]:
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


# -------------------------
# Reverse map: variable -> category
# -------------------------


VAR_TO_CATEGORY: Dict[str, str] = {}
for cat, vars_dict in LEXICON.items():
    if cat == "quantifiers":
        continue
    for var in vars_dict.keys():
        VAR_TO_CATEGORY[var] = cat


def infer_from_detected_term(
    detected_term: Optional[str],
) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """
    Try to infer (category, variable, lexicon_term)
    only from the detected_term, by trying all categories.
    """
    if not detected_term:
        return None, None, None

    detected_term = detected_term.lower()
    candidates = []

    for cat in LEXICON.keys():
        if cat == "quantifiers":
            continue
        var, lex_term = map_term_to_variable(cat, detected_term)
        if var and lex_term:
            if cat in LEXICON and var in LEXICON[cat] and lex_term in LEXICON[cat][var]:
                candidates.append((cat, var, lex_term))

    if not candidates:
        return None, None, None

    # If there are multiple matches, just pick the first (you can refine later)
    return candidates[0]


# -------------------------
# 1) Lexicon–NLP consistency
# -------------------------


def check_lexicon_nlp_consistency() -> None:
    print("=== Lexicon–NLP Consistency Check ===")
    missing_mappings = []
    for category, terms in FUZZY_TERMS.items():
        for t in terms:
            var, lex_term = map_term_to_variable(category, t)
            if var is None or lex_term is None:
                missing_mappings.append((category, t))
            else:
                if (
                    category not in LEXICON
                    or var not in LEXICON[category]
                    or lex_term not in LEXICON[category][var]
                ):
                    missing_mappings.append((category, t))

    if not missing_mappings:
        print("All FUZZY_TERMS are consistently mapped and present in LEXICON.\n")
    else:
        print("WARNING: some FUZZY_TERMS have no valid mapping:")
        for cat, t in missing_mappings:
            print(f"  - {cat}: '{t}'")
        print()


# -------------------------
# 2) Cleaning logs
# -------------------------


def clean_logs(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    cleaned: List[Dict[str, Any]] = []
    skipped_reasons = Counter()

    for row in rows:
        # Normalise raw fields
        category = (row.get("category") or "").strip().lower() or None
        detected_term = (row.get("detected_term") or "").strip().lower() or None
        var_name = (row.get("variable") or "").strip().lower() or None
        lex_term = (row.get("lexicon_term") or "").strip().lower() or None

        # 1) Infer category from variable if needed
        if category is None and var_name:
            category = VAR_TO_CATEGORY.get(var_name)

        # 2) If category / variable / term still unclear, try from detected_term alone
        if (category is None or var_name is None or lex_term is None) and detected_term:
            inf_cat, inf_var, inf_lex = infer_from_detected_term(detected_term)
            if inf_cat and (category is None):
                category = inf_cat
            if inf_var and (var_name is None):
                var_name = inf_var
            if inf_lex and (lex_term is None):
                lex_term = inf_lex

        # 3) If category is known and we have detected_term, let map_term_to_variable refine var/term
        if (var_name is None or lex_term is None) and (category and detected_term):
            mv, mt = map_term_to_variable(category, detected_term)
            if mv and mt:
                var_name, lex_term = mv, mt

        # 4) Hard validity checks
        if not category:
            skipped_reasons["missing_category"] += 1
            continue
        if not var_name:
            skipped_reasons["missing_variable"] += 1
            continue
        if not lex_term:
            skipped_reasons["missing_lexicon_term"] += 1
            continue

        if category not in LEXICON:
            skipped_reasons["unknown_category"] += 1
            continue
        if var_name not in LEXICON[category]:
            skipped_reasons["unknown_variable"] += 1
            continue
        if lex_term not in LEXICON[category][var_name]:
            skipped_reasons["unknown_lexicon_term"] += 1
            continue

        # 5) Normalise & convert numeric fields
        row["category"] = category
        row["variable"] = var_name
        row["lexicon_term"] = lex_term

        row["threshold_value"] = to_float(row.get("threshold_value"))
        row["frequency_percent"] = to_float(row.get("frequency_percent"))

        # Quantifier normalisation
        dq_raw = (row.get("detected_quantifier") or "").strip().lower()
        dq = dq_raw if dq_raw else None
        if dq == "often":
            dq_norm = "usually"
        else:
            dq_norm = dq

        row["detected_quantifier"] = dq
        row["quantifier_norm"] = dq_norm

        cleaned.append(row)

    print(f"Raw logged translations: {len(rows)}")
    print(f"Cleaned translations (with valid variable & lexicon_term): {len(cleaned)}")
    if skipped_reasons:
        print("Skipped rows by reason:")
        for reason, count in skipped_reasons.items():
            print(f"  - {reason}: {count}")
    print()
    return cleaned


# -------------------------
# 3) Basic evaluation (counts)
# -------------------------


def evaluate_basic(rows: List[Dict[str, Any]]) -> None:
    if not rows:
        print("No cleaned rows to evaluate.")
        return

    cat_counts = Counter(r["category"] for r in rows)
    var_counts = Counter((r["category"], r["variable"]) for r in rows)
    term_counts = Counter(
        (r["category"], r["variable"], r["lexicon_term"]) for r in rows
    )

    print("=== Basic statistics ===")
    print("By category:")
    for cat, c in cat_counts.most_common():
        print(f"  - {cat}: {c}")

    print("\nBy (category, variable):")
    for (cat, var), c in var_counts.most_common():
        print(f"  - {cat}/{var}: {c}")

    print("\nBy (category, variable, term):")
    for (cat, var, term), c in term_counts.most_common():
        print(f"  - {cat}/{var}/{term}: {c}")
    print()


# -------------------------
# 3b) Extended evaluation (quantifiers, thresholds)
# -------------------------


def evaluate_extended(rows: List[Dict[str, Any]]) -> None:
    if not rows:
        return

    total = len(rows)
    with_quant = sum(1 for r in rows if r.get("quantifier_norm"))
    quant_rate = with_quant / total * 100.0

    print("=== Quantifier statistics ===")
    print(f"Total cleaned translations: {total}")
    print(f"With detected quantifier: {with_quant} ({quant_rate:.1f}%)")

    q_counts = Counter(r.get("quantifier_norm") for r in rows if r.get("quantifier_norm"))
    if q_counts:
        print("Quantifier distribution (normalised):")
        for q, c in q_counts.most_common():
            print(f"  - {q}: {c}")
    print()

    # Average thresholds per (category, variable)
    agg: Dict[Tuple[str, str], Dict[str, float]] = defaultdict(
        lambda: {"th_sum": 0.0, "fq_sum": 0.0, "count": 0}
    )

    for r in rows:
        cat = r["category"]
        var = r["variable"]
        th = r.get("threshold_value")
        fq = r.get("frequency_percent")
        key = (cat, var)
        if th is not None:
            agg[key]["th_sum"] += th
        if fq is not None:
            agg[key]["fq_sum"] += fq
        agg[key]["count"] += 1

    print("=== Average thresholds & frequencies per (category, variable) ===")
    for (cat, var), vals in agg.items():
        c = vals["count"]
        th_avg = vals["th_sum"] / c if c else 0.0
        fq_avg = vals["fq_sum"] / c if c else 0.0
        print(
            f"  - {cat}/{var}: "
            f"avg threshold ≈ {th_avg:.1f}, "
            f"avg frequency% ≈ {fq_avg:.1f} (n={c})"
        )
    print()


# -------------------------
# 4) Gold standard evaluation (optional)
# -------------------------


def evaluate_against_gold(rows: List[Dict[str, Any]]) -> None:
    gold = read_csv_dicts(GOLD_PATH)

    if not gold:
        print("No file found at data/gold.csv")
        print("No gold.csv found; skipping gold evaluation.")
        return

    gold_counts = Counter(
        (g.get("category"), g.get("variable"), g.get("lexicon_term")) for g in gold
    )
    obs_counts = Counter(
        (r.get("category"), r.get("variable"), r.get("lexicon_term")) for r in rows
    )

    correct = 0
    total = sum(obs_counts.values())
    for key, count in obs_counts.items():
        if key in gold_counts:
            correct += count

    if total == 0:
        print("No cleaned rows to compare with gold.")
        return

    accuracy = correct / total * 100.0
    print("=== Gold comparison (very rough) ===")
    print(
        f"Overlapping (category, variable, lexicon_term) triples: "
        f"{correct}/{total} ≈ {accuracy:.1f}%"
    )
    print()


# -------------------------
# Main
# -------------------------


def main() -> None:
    # 1) Lexicon / NLP sanity
    check_lexicon_nlp_consistency()

    # 2) Read raw logs (no header)
    rows = read_logs_csv(LOG_PATH)

    # 3) Clean them
    clean = clean_logs(rows)

    # 4) Save cleaned logs
    write_csv_dicts(CLEAN_LOG_PATH, clean)
    print(f"Cleaned logs written to: {CLEAN_LOG_PATH}\n")

    # 5) Basic stats
    evaluate_basic(clean)

    # 6) Extended stats
    evaluate_extended(clean)

    # 7) Optional gold comparison
    evaluate_against_gold(clean)


if __name__ == "__main__":
    main()
