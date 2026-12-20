"""Rule-based deal scoring. Market prices must come from a trusted reference source."""

from dataclasses import dataclass, asdict
from typing import Any


@dataclass(frozen=True)
class DealScore:
    eligible: bool
    score: int
    discount_percent: float
    price_gap_kzt: int
    reasons: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def score_listing(
    asking_price_kzt: int,
    reference_price_kzt: int,
    *,
    max_budget_kzt: int = 100_000,
    min_discount_percent: float = 20.0,
    min_gap_kzt: int = 10_000,
) -> DealScore:
    """Score a listing against an externally supplied reference price.

    This function does not discover market prices or verify item condition.
    Those checks belong to later pipeline stages.
    """
    if asking_price_kzt <= 0 or reference_price_kzt <= 0:
        raise ValueError("Prices must be positive integers.")
    if max_budget_kzt <= 0 or min_discount_percent < 0 or min_gap_kzt < 0:
        raise ValueError("Scoring thresholds must be non-negative and budget positive.")

    gap = reference_price_kzt - asking_price_kzt
    discount = (gap / reference_price_kzt) * 100
    reasons: list[str] = []

    if asking_price_kzt > max_budget_kzt:
        reasons.append("Цена выше установленного бюджета.")
    if gap < min_gap_kzt:
        reasons.append("Разница с ориентиром рынка меньше минимального порога.")
    if discount < min_discount_percent:
        reasons.append("Скидка относительно ориентира рынка ниже порога.")

    eligible = not reasons
    if eligible:
        # Discount strength contributes up to 70 points; absolute gap up to 30.
        score = min(70, round(discount * 2.0)) + min(30, round(gap / 1_000))
        score = max(0, min(100, score))
        reasons.append("Проходит базовые ценовые фильтры; состояние и продавца нужно проверить.")
    else:
        score = 0

    return DealScore(
        eligible=eligible,
        score=score,
        discount_percent=round(discount, 1),
        price_gap_kzt=gap,
        reasons=reasons,
    )
