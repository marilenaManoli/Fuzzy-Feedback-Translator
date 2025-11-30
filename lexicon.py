# Numeric domains

TRANSPORT_DOMAIN = (0, 100)            # occupancy (%)
TRANSPORT_PUNCTUALITY_DOMAIN = (0, 30) # minutes of delay
LIGHTING_DOMAIN = (0, 300)             # lux
WASTE_DOMAIN = (0, 100)                # % on-time pickups
FREQUENCY_DOMAIN = (0, 100)            # % of times (for quantifiers)

LEXICON = {
    "transport": {
        "occupancy": {
            "low":     {"type": "triangular",    "params": [0, 25, 50]},
            "moderate":{"type": "triangular",    "params": [40, 60, 80]},
            "high":    {"type": "triangular",    "params": [70, 90, 100]},
        },

        # Additional variable for public transport punctuality
        "punctuality": {
            # Interpreted as minutes of delay
            "on_time": {"type": "triangular",    "params": [0, 2, 5]},
            "late":    {"type": "right_shoulder","params": [5, 10, 30]},
        },
    },

    "lighting": {
        "brightness": {
            "dim":    {"type": "left_shoulder",  "params": [0, 30, 50]},
            "normal": {"type": "triangular",     "params": [50, 100, 150]},
            "bright": {"type": "right_shoulder", "params": [150, 200, 300]},
        }
    },

    "waste": {
        "schedule_compliance": {
            "irregular": {"type": "left_shoulder",  "params": [0, 50, 70]},
            "regular":   {"type": "right_shoulder", "params": [80, 90, 100]},
        }
    },

    "quantifiers": {
        # Interpreted on FREQUENCY_DOMAIN
        "sometimes":     {"range": (30, 50)},
        "usually":       {"range": (70, 90)},
        "most":          {"range": (80, 100)},
        "rarely":        {"range": (5, 20)},
        "almost_always": {"range": (90, 100)},
    },
}

VARIABLE_META = {
    ("transport", "occupancy"): {
        "label": "Occupancy",
        "unit": "%",
        "description": "Approximate percentage of seats/space used."
    },
    ("transport", "punctuality"): {
        "label": "Delay",
        "unit": "min",
        "description": "Delay in minutes compared to scheduled time."
    },
    ("lighting", "brightness"): {
        "label": "Brightness",
        "unit": "lux",
        "description": "Approximate illumination level."
    },
    ("waste", "schedule_compliance"): {
        "label": "Schedule compliance",
        "unit": "%",
        "description": "Share of collections happening on time."
    },
}
