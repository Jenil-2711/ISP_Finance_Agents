"""Credit score bands. The band is always calculated from the score, never stored."""

BANDS = ["750_and_above", "700_749", "650_699", "below_650"]


def credit_score_band(score: int) -> str:
    if not 300 <= score <= 900:
        raise ValueError(f"credit score {score} is outside 300-900")
    if score >= 750:
        return "750_and_above"
    if score >= 700:
        return "700_749"
    if score >= 650:
        return "650_699"
    return "below_650"
