from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Locale(str, Enum):
    TR = "tr"
    EN = "en"


class Rating(str, Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


class RatioResult(BaseModel):
    name_tr: str
    name_en: str
    short_name: str
    value: Optional[float] = None
    formatted: str = ""
    rating: Rating = Rating.NEUTRAL
    quarters: dict[str, Optional[float]] = Field(default_factory=dict)


class QuarterlyMetric(BaseModel):
    name_tr: str
    name_en: str
    current_year: list[Optional[float]] = Field(default_factory=list)
    prior_year: list[Optional[float]] = Field(default_factory=list)
    yoy_change_pct: Optional[float] = None
    current_period_value: Optional[float] = None
    prior_period_value: Optional[float] = None


class HistoricalRating(BaseModel):
    period: str
    positive: int = 0
    neutral: int = 0
    negative: int = 0


class FinancialData(BaseModel):
    """Raw extracted data from a KAP financial statement PDF."""

    ticker: str = ""
    company_name: str = ""
    sector_tr: str = ""
    sector_en: str = ""
    period: str = ""  # e.g. "2025/12"

    # Balance sheet
    total_assets: dict[str, float] = Field(default_factory=dict)
    total_equity: dict[str, float] = Field(default_factory=dict)
    total_liabilities: dict[str, float] = Field(default_factory=dict)
    cash_and_equivalents: dict[str, float] = Field(default_factory=dict)
    short_term_debt: dict[str, float] = Field(default_factory=dict)
    long_term_debt: dict[str, float] = Field(default_factory=dict)

    # Income statement
    net_sales: dict[str, float] = Field(default_factory=dict)
    gross_profit: dict[str, float] = Field(default_factory=dict)
    operating_profit: dict[str, float] = Field(default_factory=dict)
    net_income: dict[str, float] = Field(default_factory=dict)
    ebitda: dict[str, float] = Field(default_factory=dict)

    # Cash flow
    operating_cash_flow: dict[str, float] = Field(default_factory=dict)
    capex: dict[str, float] = Field(default_factory=dict)
    free_cash_flow: dict[str, float] = Field(default_factory=dict)

    # Market data (user-provided or fetched)
    stock_price: Optional[float] = None
    shares_outstanding: Optional[float] = None
    market_cap: Optional[float] = None
    prior_year_stock_price: Optional[float] = None


class AnalysisRequest(BaseModel):
    ticker: str
    stock_price: Optional[float] = None
    shares_outstanding: Optional[float] = None
    locale: Locale = Locale.TR


class AnalysisResult(BaseModel):
    ticker: str
    company_name: str
    sector_tr: str
    sector_en: str
    period: str

    stock_price: Optional[float] = None
    price_change_1y_pct: Optional[float] = None
    price_change_period_pct: Optional[float] = None

    ratios: list[RatioResult] = Field(default_factory=list)
    positive_count: int = 0
    neutral_count: int = 0
    negative_count: int = 0
    investment_score: float = 0.0

    quarterly_metrics: list[QuarterlyMetric] = Field(default_factory=list)
    historical_ratings: list[HistoricalRating] = Field(default_factory=list)

    tweet_text: str = ""
    locale: Locale = Locale.TR
