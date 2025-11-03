TRANSPORT_DOMAIN = (0, 100)   # occupancy (%)
LIGHTING_DOMAIN = (0, 300)    # lux
WASTE_DOMAIN = (0, 100)       # % on-time pickups
FREQUENCY_DOMAIN = (0, 100)   # % of times

LEXICON = {
    "transport": {
        "occupancy": {
            "low":    {"type": "triangular", "params": [0, 25, 50]},
            "moderate":{"type": "triangular", "params": [40, 60, 80]},
            "high":   {"type": "triangular", "params": [70, 90, 100]},
        }
    },
    "lighting": {
        "brightness": {
            "dim":    {"type": "left_shoulder", "params": [0, 30, 50]},
            "normal": {"type": "triangular", "params": [50, 100, 150]},
            "bright": {"type": "right_shoulder", "params": [150, 200, 300]},
        }
    },
    "waste": {
        "schedule_compliance": {
            "irregular": {"type": "left_shoulder", "params": [0, 50, 70]},
            "regular":   {"type": "right_shoulder", "params": [80, 90, 100]},
        }
    },
    "quantifiers": {
        "sometimes": {"range": (30, 50)},   # %
        "usually":   {"range": (70, 90)},
        "most":      {"range": (80, 100)},
    }
}
