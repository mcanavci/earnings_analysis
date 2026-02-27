from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from models.schemas import Rating, RatioResult

THRESHOLDS_PATH = Path(__file__).parent.parent / "config" / "thresholds.json"

# Ratios where lower values are better
LOWER_IS_BETTER = {
    "PD_DD", "F_K", "FD_FAVOK", "PD_NPK", "FD_NS",
    "NET_BORC_FAVOK", "DEBT_TO_EQUITY",
}

# Ratios where higher values are better
HIGHER_IS_BETTER = {
    "NPK_PD", "OZKAYNAK_KAR", "EFK", "HBK_GROWTH",
    "NET_SALES_GROWTH", "EBITDA_MARGIN", "NET_MARGIN",
    "ASSET_TURNOVER", "CURRENT_RATIO",
}


def _load_thresholds(sector: str = "default") -> dict:
    with open(THRESHOLDS_PATH) as f:
        all_thresholds = json.load(f)
    return all_thresholds.get(sector, all_thresholds.get("default", {}))


def rate_ratio(ratio: RatioResult, thresholds: dict) -> Rating:
    """Assign a rating to a single ratio based on threshold config."""
    if ratio.value is None:
        return Rating.NEUTRAL

    cfg = thresholds.get(ratio.short_name)
    if not cfg:
        return Rating.NEUTRAL

    val = ratio.value

    if ratio.short_name in LOWER_IS_BETTER:
        pos_max = cfg.get("positive_max")
        neg_min = cfg.get("negative_min")
        if pos_max is not None and val <= pos_max:
            return Rating.POSITIVE
        if neg_min is not None and val >= neg_min:
            return Rating.NEGATIVE
        return Rating.NEUTRAL

    if ratio.short_name in HIGHER_IS_BETTER:
        pos_min = cfg.get("positive_min")
        neg_max = cfg.get("negative_max")
        if pos_min is not None and val >= pos_min:
            return Rating.POSITIVE
        if neg_max is not None and val <= neg_max:
            return Rating.NEGATIVE
        return Rating.NEUTRAL

    return Rating.NEUTRAL


def rate_all(
    ratios: list[RatioResult],
    sector: str = "default",
) -> tuple[list[RatioResult], int, int, int, float]:
    """Rate all ratios and compute summary counts + investment score."""
    thresholds = _load_thresholds(sector)

    positive = 0
    neutral = 0
    negative = 0

    for r in ratios:
        r.rating = rate_ratio(r, thresholds)
        if r.value is not None:
            if r.rating == Rating.POSITIVE:
                positive += 1
            elif r.rating == Rating.NEGATIVE:
                negative += 1
            else:
                neutral += 1

    total = positive + neutral + negative
    score = (positive / total * 100) if total > 0 else 0.0

    return ratios, positive, neutral, negative, round(score, 1)
