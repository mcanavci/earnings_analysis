from __future__ import annotations

import logging
import tempfile
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from models.schemas import (
    AnalysisResult,
    FinancialData,
    Locale,
    QuarterlyMetric,
)
from services.chart_generator import generate_dashboard_image
from services.pdf_parser import parse_kap_pdf
from services.ratio_calculator import compute_ratios
from services.rating_engine import rate_all
from services.stock_fetcher import fetch_stock_info
from services.summary_generator import generate_tweet

logger = logging.getLogger(__name__)

app = FastAPI(title="Earnings Analysis API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_reports: dict[str, AnalysisResult] = {}
_financial_data: dict[str, FinancialData] = {}


def _build_quarterly_metrics(fd: FinancialData) -> list[QuarterlyMetric]:
    metrics_config = [
        ("Firma Değeri", "Enterprise Value", fd.total_assets),
        ("Yıllık Kar", "Annual Profit", fd.net_income),
        ("Toplam Varlıklar", "Total Assets", fd.total_assets),
        ("Satışlar", "Sales", fd.net_sales),
        ("Özkaynaklar", "Equity", fd.total_equity),
        ("FAVÖK", "EBITDA", fd.ebitda),
    ]

    results = []
    for name_tr, name_en, data in metrics_config:
        if not data:
            results.append(QuarterlyMetric(name_tr=name_tr, name_en=name_en))
            continue

        sorted_periods = sorted(data.keys())
        all_values = [data[p] for p in sorted_periods]

        if len(all_values) > 4:
            current_year = all_values[-4:]
            prior_year = all_values[-8:-4] if len(all_values) >= 8 else all_values[:-4]
        else:
            current_year = all_values
            prior_year = []

        current_val = current_year[-1] if current_year else None
        prior_val = prior_year[-1] if prior_year else None

        yoy = None
        if current_val is not None and prior_val is not None and prior_val != 0:
            yoy = ((current_val - prior_val) / abs(prior_val)) * 100

        results.append(QuarterlyMetric(
            name_tr=name_tr,
            name_en=name_en,
            current_year=current_year,
            prior_year=prior_year,
            yoy_change_pct=yoy,
            current_period_value=current_val,
            prior_period_value=prior_val,
        ))

    return results


def _run_analysis(fd: FinancialData, loc: Locale) -> tuple[str, AnalysisResult]:
    """Shared analysis pipeline: ratios -> ratings -> charts -> tweet."""
    ratios = compute_ratios(fd)
    ratios, pos, neu, neg, score = rate_all(ratios)
    quarterly = _build_quarterly_metrics(fd)

    result = AnalysisResult(
        ticker=fd.ticker,
        company_name=fd.company_name,
        sector_tr=fd.sector_tr,
        sector_en=fd.sector_en,
        period=fd.period,
        stock_price=fd.stock_price,
        price_change_1y_pct=getattr(fd, "_price_change_1y", None),
        price_change_period_pct=getattr(fd, "_price_change_period", None),
        ratios=ratios,
        positive_count=pos,
        neutral_count=neu,
        negative_count=neg,
        investment_score=score,
        quarterly_metrics=quarterly,
        locale=loc,
    )
    result.tweet_text = generate_tweet(result)

    report_id = str(uuid.uuid4())[:8]
    _reports[report_id] = result
    _financial_data[report_id] = fd
    return report_id, result


@app.post("/api/analyze")
async def analyze(
    file: UploadFile = File(...),
    ticker: str = Form(""),
    stock_price: float | None = Form(None),
    shares_outstanding: float | None = Form(None),
    sector_tr: str = Form(""),
    sector_en: str = Form(""),
    locale: str = Form("tr"),
):
    """Upload a KAP PDF. Ticker, price, shares, sector auto-detected."""
    suffix = Path(file.filename).suffix if file.filename else ".pdf"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        fd = parse_kap_pdf(tmp_path)
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    # Use user-provided ticker or what the PDF parser found
    if ticker.strip():
        fd.ticker = ticker.strip().upper()

    if not fd.ticker:
        return JSONResponse(
            status_code=400,
            content={"error": "Ticker could not be detected from PDF. Please provide it manually."},
        )

    # Auto-fetch stock data from Yahoo Finance
    stock_info = fetch_stock_info(fd.ticker)
    stock_fetched = stock_info is not None

    if stock_info:
        if not fd.company_name:
            fd.company_name = stock_info.company_name
        if not fd.sector_tr:
            fd.sector_tr = stock_info.sector_tr
        if not fd.sector_en:
            fd.sector_en = stock_info.sector_en
        if fd.shares_outstanding is None:
            fd.shares_outstanding = stock_info.shares_outstanding
        fd.stock_price = stock_info.price
        fd.market_cap = stock_info.market_cap
        # Stash price changes for the result
        fd._price_change_1y = stock_info.price_change_1y_pct  # type: ignore[attr-defined]
        fd._price_change_period = stock_info.price_change_period_pct  # type: ignore[attr-defined]

    # Manual overrides always win
    if stock_price is not None:
        fd.stock_price = stock_price
    if shares_outstanding is not None:
        fd.shares_outstanding = shares_outstanding
    if fd.stock_price and fd.shares_outstanding:
        fd.market_cap = fd.stock_price * fd.shares_outstanding
    if sector_tr:
        fd.sector_tr = sector_tr
    if sector_en:
        fd.sector_en = sector_en

    loc = Locale.TR if locale == "tr" else Locale.EN
    report_id, result = _run_analysis(fd, loc)

    return JSONResponse(content={
        "report_id": report_id,
        "result": result.model_dump(),
        "auto_detected": {
            "ticker": fd.ticker,
            "company_name": fd.company_name,
            "period": fd.period,
            "stock_price": fd.stock_price,
            "shares_outstanding": fd.shares_outstanding,
            "sector_tr": fd.sector_tr,
            "sector_en": fd.sector_en,
            "stock_fetched": stock_fetched,
        },
    })


@app.post("/api/stock-info/{ticker}")
async def get_stock_info(ticker: str):
    """Fetch live stock data for a BIST ticker."""
    info = fetch_stock_info(ticker)
    if not info:
        return JSONResponse(
            status_code=404,
            content={"error": f"Could not fetch data for {ticker}"},
        )
    return JSONResponse(content={
        "price": info.price,
        "shares_outstanding": info.shares_outstanding,
        "market_cap": info.market_cap,
        "company_name": info.company_name,
        "sector_tr": info.sector_tr,
        "sector_en": info.sector_en,
        "price_change_1y_pct": info.price_change_1y_pct,
        "price_change_period_pct": info.price_change_period_pct,
    })


@app.post("/api/analyze-manual")
async def analyze_manual(payload: dict):
    fd = FinancialData(**payload.get("financial_data", {}))
    locale_str = payload.get("locale", "tr")
    loc = Locale.TR if locale_str == "tr" else Locale.EN

    # Auto-fetch if ticker provided
    if fd.ticker and fd.stock_price is None:
        stock_info = fetch_stock_info(fd.ticker)
        if stock_info:
            fd.stock_price = stock_info.price
            if fd.shares_outstanding is None:
                fd.shares_outstanding = stock_info.shares_outstanding
            fd.market_cap = stock_info.market_cap
            if not fd.company_name:
                fd.company_name = stock_info.company_name
            if not fd.sector_tr:
                fd.sector_tr = stock_info.sector_tr
            if not fd.sector_en:
                fd.sector_en = stock_info.sector_en

    report_id, result = _run_analysis(fd, loc)

    return JSONResponse(content={
        "report_id": report_id,
        "result": result.model_dump(),
    })


@app.get("/api/report/{report_id}")
async def get_report(report_id: str):
    result = _reports.get(report_id)
    if not result:
        return JSONResponse(status_code=404, content={"error": "Report not found"})
    return JSONResponse(content={"result": result.model_dump()})


@app.get("/api/report/{report_id}/image")
async def get_report_image(report_id: str):
    result = _reports.get(report_id)
    if not result:
        return JSONResponse(status_code=404, content={"error": "Report not found"})
    img_bytes = generate_dashboard_image(result)
    return Response(content=img_bytes, media_type="image/png")


@app.get("/api/report/{report_id}/tweet")
async def get_tweet(report_id: str):
    result = _reports.get(report_id)
    if not result:
        return JSONResponse(status_code=404, content={"error": "Report not found"})
    return JSONResponse(content={"tweet": result.tweet_text})


@app.get("/api/health")
async def health():
    return {"status": "ok"}
