from __future__ import annotations

from typing import Optional

from models.schemas import FinancialData, RatioResult


def _safe_div(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None or b == 0:
        return None
    return a / b


def _fmt(val: Optional[float], pct: bool = False, decimals: int = 2) -> str:
    if val is None:
        return "-"
    if pct:
        return f"{val * 100:.{decimals}f}%"
    return f"{val:.{decimals}f}"


def _latest_value(data: dict[str, float]) -> Optional[float]:
    """Get the most recent period's value."""
    if not data:
        return None
    latest_key = sorted(data.keys())[-1]
    return data[latest_key]


def _prior_value(data: dict[str, float]) -> Optional[float]:
    """Get the second-most-recent period's value (prior year same quarter)."""
    if len(data) < 2:
        return None
    sorted_keys = sorted(data.keys())
    return data[sorted_keys[-2]]


def compute_ratios(fd: FinancialData) -> list[RatioResult]:
    """Compute all financial ratios from extracted financial data."""
    market_cap = fd.market_cap
    if market_cap is None and fd.stock_price and fd.shares_outstanding:
        market_cap = fd.stock_price * fd.shares_outstanding

    equity = _latest_value(fd.total_equity)
    total_assets = _latest_value(fd.total_assets)
    net_income_val = _latest_value(fd.net_income)
    net_income_prior = _prior_value(fd.net_income)
    net_sales_val = _latest_value(fd.net_sales)
    net_sales_prior = _prior_value(fd.net_sales)
    ebitda_val = _latest_value(fd.ebitda)
    fcf_val = _latest_value(fd.free_cash_flow)

    cash = _latest_value(fd.cash_and_equivalents) or 0
    st_debt = _latest_value(fd.short_term_debt) or 0
    lt_debt = _latest_value(fd.long_term_debt) or 0
    net_debt = st_debt + lt_debt - cash

    enterprise_value = None
    if market_cap is not None:
        enterprise_value = market_cap + net_debt

    eps = _safe_div(net_income_val, fd.shares_outstanding)
    eps_prior = _safe_div(net_income_prior, fd.shares_outstanding)
    eps_growth = _safe_div(
        (eps - eps_prior) if eps is not None and eps_prior is not None else None,
        abs(eps_prior) if eps_prior else None,
    )

    # Build per-quarter ratio history
    def _build_quarter_history(
        numerator: dict[str, float],
        denominator: dict[str, float] | float | None,
        invert: bool = False,
    ) -> dict[str, Optional[float]]:
        result = {}
        for period in sorted(numerator.keys()):
            n = numerator.get(period)
            if isinstance(denominator, dict):
                d = denominator.get(period)
            else:
                d = denominator
            val = _safe_div(n, d) if not invert else _safe_div(d, n)
            result[period] = val
        return result

    ratios = [
        RatioResult(
            name_tr="PD/DD",
            name_en="P/B",
            short_name="PD_DD",
            value=_safe_div(market_cap, equity),
            formatted=_fmt(_safe_div(market_cap, equity)),
            quarters=_build_quarter_history(
                fd.total_equity,
                market_cap,
                invert=True,
            ) if market_cap else {},
        ),
        RatioResult(
            name_tr="F/K",
            name_en="P/E",
            short_name="F_K",
            value=_safe_div(market_cap, net_income_val),
            formatted=_fmt(_safe_div(market_cap, net_income_val)),
            quarters={},
        ),
        RatioResult(
            name_tr="FD/FAVÖK",
            name_en="EV/EBITDA",
            short_name="FD_FAVOK",
            value=_safe_div(enterprise_value, ebitda_val),
            formatted=_fmt(_safe_div(enterprise_value, ebitda_val)),
            quarters={},
        ),
        RatioResult(
            name_tr="PD/NPK",
            name_en="P/FCF",
            short_name="PD_NPK",
            value=_safe_div(market_cap, fcf_val),
            formatted=_fmt(_safe_div(market_cap, fcf_val)),
            quarters={},
        ),
        RatioResult(
            name_tr="FD/NS",
            name_en="EV/Sales",
            short_name="FD_NS",
            value=_safe_div(enterprise_value, net_sales_val),
            formatted=_fmt(_safe_div(enterprise_value, net_sales_val)),
            quarters={},
        ),
        RatioResult(
            name_tr="NPK/PD",
            name_en="FCF Yield",
            short_name="NPK_PD",
            value=_safe_div(fcf_val, market_cap),
            formatted=_fmt(_safe_div(fcf_val, market_cap), pct=True),
            quarters={},
        ),
        RatioResult(
            name_tr="Özkaynak Kar.",
            name_en="ROE",
            short_name="OZKAYNAK_KAR",
            value=_safe_div(net_income_val, equity),
            formatted=_fmt(_safe_div(net_income_val, equity), pct=True),
            quarters=_build_quarter_history(fd.net_income, fd.total_equity),
        ),
        RatioResult(
            name_tr="Net Borç/FAVÖK",
            name_en="Net Debt/EBITDA",
            short_name="NET_BORC_FAVOK",
            value=_safe_div(net_debt, ebitda_val),
            formatted=_fmt(_safe_div(net_debt, ebitda_val)),
            quarters={},
        ),
        RatioResult(
            name_tr="EFK",
            name_en="Equity Ratio",
            short_name="EFK",
            value=_safe_div(equity, total_assets),
            formatted=_fmt(_safe_div(equity, total_assets), pct=True),
            quarters=_build_quarter_history(fd.total_equity, fd.total_assets),
        ),
        RatioResult(
            name_tr="HBK",
            name_en="EPS",
            short_name="HBK",
            value=eps,
            formatted=_fmt(eps),
            quarters={},
        ),
        RatioResult(
            name_tr="HBK Büyüme",
            name_en="EPS Growth",
            short_name="HBK_GROWTH",
            value=eps_growth,
            formatted=_fmt(eps_growth, pct=True),
            quarters={},
        ),
        RatioResult(
            name_tr="Net Satış Büyüme",
            name_en="Revenue Growth",
            short_name="NET_SALES_GROWTH",
            value=_safe_div(
                (net_sales_val - net_sales_prior) if net_sales_val and net_sales_prior else None,
                abs(net_sales_prior) if net_sales_prior else None,
            ),
            formatted=_fmt(
                _safe_div(
                    (net_sales_val - net_sales_prior) if net_sales_val and net_sales_prior else None,
                    abs(net_sales_prior) if net_sales_prior else None,
                ),
                pct=True,
            ),
            quarters={},
        ),
        RatioResult(
            name_tr="FAVÖK Marjı",
            name_en="EBITDA Margin",
            short_name="EBITDA_MARGIN",
            value=_safe_div(ebitda_val, net_sales_val),
            formatted=_fmt(_safe_div(ebitda_val, net_sales_val), pct=True),
            quarters=_build_quarter_history(fd.ebitda, fd.net_sales),
        ),
        RatioResult(
            name_tr="Net Kar Marjı",
            name_en="Net Margin",
            short_name="NET_MARGIN",
            value=_safe_div(net_income_val, net_sales_val),
            formatted=_fmt(_safe_div(net_income_val, net_sales_val), pct=True),
            quarters=_build_quarter_history(fd.net_income, fd.net_sales),
        ),
        RatioResult(
            name_tr="Aktif Devir Hızı",
            name_en="Asset Turnover",
            short_name="ASSET_TURNOVER",
            value=_safe_div(net_sales_val, total_assets),
            formatted=_fmt(_safe_div(net_sales_val, total_assets)),
            quarters=_build_quarter_history(fd.net_sales, fd.total_assets),
        ),
        RatioResult(
            name_tr="Borç/Özkaynak",
            name_en="Debt/Equity",
            short_name="DEBT_TO_EQUITY",
            value=_safe_div(st_debt + lt_debt, equity),
            formatted=_fmt(_safe_div(st_debt + lt_debt, equity)),
            quarters={},
        ),
    ]

    return ratios
