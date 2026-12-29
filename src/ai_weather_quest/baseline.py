from math import isclose


def ranked_score(probabilities, observed):
    """Sum squared errors across ordered category boundaries."""
    if len(probabilities) not in (3, 5) or not 0 <= observed < len(probabilities):
        raise ValueError("Expected a valid tercile or quintile observation")
    if any(p < 0 for p in probabilities) or not isclose(sum(probabilities), 1):
        raise ValueError("Invalid probability distribution")
    cumulative = score = 0.0
    for boundary, probability in enumerate(probabilities[:-1]):
        cumulative += probability
        score += (cumulative - int(observed <= boundary)) ** 2
    return score


def demo():
    return {"uniform": ranked_score([0.2] * 5, 2), "forecast": ranked_score([0.1, 0.1, 0.6, 0.1, 0.1], 2)}
