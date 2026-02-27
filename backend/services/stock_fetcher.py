from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import yfinance as yf

logger = logging.getLogger(__name__)

# BIST sector mapping (ticker prefix heuristics + known sectors)
BIST_SECTORS: dict[str, tuple[str, str]] = {
    "TRALT": ("Madencilik - Taş Ocak", "Mining - Quarry"),
    "THYAO": ("Ulaştırma", "Transportation"),
    "SISE": ("Cam", "Glass"),
    "EREGL": ("Demir Çelik", "Iron & Steel"),
    "ASELS": ("Savunma", "Defense"),
    "TUPRS": ("Petrokimya", "Petrochemicals"),
    "BIMAS": ("Perakende Ticaret", "Retail Trade"),
    "KCHOL": ("Holdingler", "Holdings"),
    "GARAN": ("Bankacılık", "Banking"),
    "AKBNK": ("Bankacılık", "Banking"),
    "YKBNK": ("Bankacılık", "Banking"),
    "ISCTR": ("Bankacılık", "Banking"),
    "SAHOL": ("Holdingler", "Holdings"),
    "TCELL": ("Telekomünikasyon", "Telecommunications"),
    "TOASO": ("Otomotiv", "Automotive"),
    "FROTO": ("Otomotiv", "Automotive"),
    "PETKM": ("Petrokimya", "Petrochemicals"),
    "KOZAL": ("Madencilik", "Mining"),
    "KOZAA": ("Madencilik", "Mining"),
    "EKGYO": ("GYO", "REIT"),
    "PGSUS": ("Ulaştırma", "Transportation"),
    "TAVHL": ("Ulaştırma - Havalimanı", "Transportation - Airport"),
    "VESTL": ("Dayanıklı Tüketim", "Consumer Durables"),
    "ARCLK": ("Dayanıklı Tüketim", "Consumer Durables"),
    "SASA": ("Kimya", "Chemicals"),
    "ENKAI": ("İnşaat", "Construction"),
}


@dataclass
class StockInfo:
    price: float
    shares_outstanding: float
    market_cap: float
    company_name: str
    sector_tr: str
    sector_en: str
    price_change_1y_pct: Optional[float] = None
    price_change_period_pct: Optional[float] = None
    currency: str = "TRY"


def fetch_stock_info(ticker: str) -> Optional[StockInfo]:
    """Fetch stock data from Yahoo Finance. BIST tickers use .IS suffix."""
    yahoo_ticker = ticker.upper()
    if not yahoo_ticker.endswith(".IS"):
        yahoo_ticker = f"{yahoo_ticker}.IS"

    try:
        stock = yf.Ticker(yahoo_ticker)
        info = stock.info

        price = info.get("currentPrice") or info.get("regularMarketPrice") or info.get("previousClose")
        if price is None:
            logger.warning(f"No price found for {yahoo_ticker}")
            return None

        shares = info.get("sharesOutstanding") or info.get("impliedSharesOutstanding")
        market_cap = info.get("marketCap")
        if market_cap is None and price and shares:
            market_cap = price * shares

        company_name = info.get("longName") or info.get("shortName") or ""

        # Sector from Yahoo or our mapping
        sector_en = info.get("sector") or info.get("industry") or ""
        sector_tr = ""
        clean_ticker = ticker.upper().replace(".IS", "")
        if clean_ticker in BIST_SECTORS:
            sector_tr, sector_en_mapped = BIST_SECTORS[clean_ticker]
            if not sector_en:
                sector_en = sector_en_mapped
        elif sector_en:
            sector_tr = sector_en  # fallback: use English name

        # 1-year price change
        price_change_1y = None
        price_change_period = None
        try:
            hist = stock.history(period="1y")
            if len(hist) > 1:
                first_price = hist["Close"].iloc[0]
                last_price = hist["Close"].iloc[-1]
                if first_price and first_price > 0:
                    price_change_1y = ((last_price - first_price) / first_price) * 100

                # Last quarter change (~63 trading days)
                if len(hist) > 63:
                    quarter_ago = hist["Close"].iloc[-63]
                    if quarter_ago and quarter_ago > 0:
                        price_change_period = ((last_price - quarter_ago) / quarter_ago) * 100
        except Exception as e:
            logger.warning(f"Could not fetch historical prices for {yahoo_ticker}: {e}")

        return StockInfo(
            price=float(price),
            shares_outstanding=float(shares) if shares else 0,
            market_cap=float(market_cap) if market_cap else 0,
            company_name=company_name,
            sector_tr=sector_tr,
            sector_en=sector_en,
            price_change_1y_pct=round(price_change_1y, 1) if price_change_1y is not None else None,
            price_change_period_pct=round(price_change_period, 1) if price_change_period is not None else None,
        )

    except Exception as e:
        logger.error(f"Failed to fetch stock info for {yahoo_ticker}: {e}")
        return None
