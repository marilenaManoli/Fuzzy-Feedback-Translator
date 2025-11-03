import numpy as np
import matplotlib.pyplot as plt


def triangular(x, a, b, c):
    return np.maximum(np.minimum((x-a)/(b-a), (c-x)/(c-b)), 0)

def left_shoulder(x, a, b, c):
    # high membership from a to b, then decreases to c
    return np.where(x <= a, 1,
           np.where(x >= c, 0,
           np.maximum((c - x) / (c - b), 0)))

def right_shoulder(x, a, b, c):
    return np.where(x <= a, 0,
           np.where(x >= c, 1,
           np.maximum((x - a) / (b - a), 0)))

def representative_value(term_def, domain):
    # simple: take middle of the core region
    t = term_def["type"]
    a, b, c = term_def["params"]
    if t == "triangular":
        return b
    elif t in ("left_shoulder", "right_shoulder"):
        return (b + c) / 2  # heuristic

def quantifier_to_percent(q_def):
    low, high = q_def["range"]
    return (low + high) / 2

def plot_membership(term_name, term_def, domain):
    xs = np.linspace(domain[0], domain[1], 200)
    if term_def["type"] == "triangular":
        ys = triangular(xs, *term_def["params"])
    elif term_def["type"] == "left_shoulder":
        ys = left_shoulder(xs, *term_def["params"])
    else:
        ys = right_shoulder(xs, *term_def["params"])

    fig, ax = plt.subplots()
    ax.plot(xs, ys)
    ax.set_xlabel("Domain")
    ax.set_ylabel("Membership")
    ax.set_title(f"Fuzzy set: {term_name}")
    return fig