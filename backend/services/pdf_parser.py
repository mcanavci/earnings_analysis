from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pdfplumber

from models.schemas import FinancialData

# Common Turkish financial statement line-item patterns
BALANCE_SHEET_KEYWORDS = {
    "total_assets": [
        r"toplam\s+varlıklar",
        r"toplam\s+aktifler",
        r"total\s+assets",
    ],
    "total_equity": [
        r"ana\s+ortaklığa\s+ait\s+özkaynaklar",
        r"toplam\s+özkaynaklar",
        r"total\s+equity",
    ],
    "total_liabilities": [
        r"toplam\s+yükümlülükler",
        r"toplam\s+borçlar",
        r"total\s+liabilities",
    ],
    "cash_and_equivalents": [
        r"nakit\s+ve\s+nakit\s+benzerleri",
        r"cash\s+and\s+cash\s+equivalents",
    ],
    "short_term_debt": [
        r"kısa\s+vadeli\s+borçlanmalar",
        r"short.term\s+borrowings",
    ],
    "long_term_debt": [
        r"uzun\s+vadeli\s+borçlanmalar",
        r"long.term\s+borrowings",
    ],
}

INCOME_STMT_KEYWORDS = {
    "net_sales": [
        r"hasılat",
        r"net\s+satışlar",
        r"revenue",
    ],
    "gross_profit": [
        r"brüt\s+kar",
        r"gross\s+profit",
    ],
    "operating_profit": [
        r"esas\s+faaliyet\s+karı",
        r"faaliyet\s+karı",
        r"operating\s+profit",
    ],
    "net_income": [
        r"dönem\s+karı",
        r"net\s+dönem\s+karı",
        r"net\s+kar",
        r"net\s+income",
        r"profit\s+for\s+the\s+period",
    ],
}

CASH_FLOW_KEYWORDS = {
    "operating_cash_flow": [
        r"işletme\s+faaliyetlerinden\s+nakit",
        r"operating\s+activities",
    ],
    "capex": [
        r"maddi\s+ve\s+maddi\s+olmayan\s+duran\s+varlık",
        r"yatırım\s+faaliyetleri",
        r"capital\s+expenditure",
    ],
}


def _clean_number(text: str) -> float | None:
    """Parse a Turkish-formatted number string into a float."""
    if not text or text.strip() in ("-", "", "—", "–"):
        return None
    text = text.strip().replace(" ", "")
    # Turkish format: 1.234.567,89 -> 1234567.89
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        text = text.replace(",", ".")
    # Remove parentheses (negative numbers)
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1]
    try:
        val = float(text)
        return -val if negative else val
    except ValueError:
        return None


def _match_keyword(text: str, patterns: list[str]) -> bool:
    text_lower = text.lower().strip()
    return any(re.search(p, text_lower) for p in patterns)


def _extract_periods_from_header(header: list[str]) -> list[str]:
    """Extract period labels from table header row."""
    periods = []
    for cell in header:
        if not cell:
            continue
        # Match patterns like "31.12.2025", "2025/12", "01.01-31.12.2025"
        match = re.search(r"(\d{4})[/.]?(\d{1,2})", str(cell))
        if match:
            year, month = match.group(1), match.group(2).zfill(2)
            periods.append(f"{year}/{month}")
        else:
            periods.append(str(cell).strip())
    return periods


def _extract_line_items(
    tables: list[list[list[str]]],
    keywords: dict[str, list[str]],
) -> dict[str, dict[str, float]]:
    """Extract financial line items from parsed tables."""
    results: dict[str, dict[str, float]] = {k: {} for k in keywords}

    for table in tables:
        if len(table) < 2:
            continue

        header = table[0]
        periods = _extract_periods_from_header(header)

        for row in table[1:]:
            if not row or not row[0]:
                continue
            label = str(row[0])

            for field, patterns in keywords.items():
                if _match_keyword(label, patterns):
                    for i, cell_val in enumerate(row[1:], start=0):
                        if i < len(periods):
                            num = _clean_number(str(cell_val) if cell_val else "")
                            if num is not None:
                                results[field][periods[i]] = num
    return results


def parse_kap_pdf(file_path: str | Path) -> FinancialData:
    """Parse a KAP financial statement PDF and extract structured data."""
    path = Path(file_path)
    all_tables: list[list[list[str]]] = []
    full_text = ""

    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            full_text += page_text + "\n"

            tables = page.extract_tables()
            for tbl in tables:
                cleaned = []
                for row in tbl:
                    cleaned.append([str(c).strip() if c else "" for c in row])
                all_tables.append(cleaned)

    # Try extracting ticker from filename if present
    filename_ticker = ""
    fname = path.stem.upper()
    fname_match = re.search(r"\b([A-Z]{3,5})\b", fname)
    if fname_match:
        candidate = fname_match.group(1)
        if candidate not in ("PDF", "TMS", "TFRS", "SPK", "KAP", "BDDK"):
            filename_ticker = candidate

    # Extract company info from text
    ticker = _extract_ticker(full_text) or filename_ticker
    company_name = _extract_company_name(full_text)
    period = _extract_period(full_text)
    shares_outstanding = _extract_shares_outstanding(full_text, all_tables)

    # Extract financial line items
    bs_data = _extract_line_items(all_tables, BALANCE_SHEET_KEYWORDS)
    is_data = _extract_line_items(all_tables, INCOME_STMT_KEYWORDS)
    cf_data = _extract_line_items(all_tables, CASH_FLOW_KEYWORDS)

    # Compute derived fields
    fcf = {}
    if cf_data.get("operating_cash_flow") and cf_data.get("capex"):
        for p in cf_data["operating_cash_flow"]:
            ocf = cf_data["operating_cash_flow"].get(p, 0)
            cx = abs(cf_data["capex"].get(p, 0))
            fcf[p] = ocf - cx

    # Compute EBITDA if not directly available
    ebitda = _compute_ebitda(is_data, all_tables)

    return FinancialData(
        ticker=ticker,
        company_name=company_name,
        period=period,
        shares_outstanding=shares_outstanding,
        total_assets=bs_data.get("total_assets", {}),
        total_equity=bs_data.get("total_equity", {}),
        total_liabilities=bs_data.get("total_liabilities", {}),
        cash_and_equivalents=bs_data.get("cash_and_equivalents", {}),
        short_term_debt=bs_data.get("short_term_debt", {}),
        long_term_debt=bs_data.get("long_term_debt", {}),
        net_sales=is_data.get("net_sales", {}),
        gross_profit=is_data.get("gross_profit", {}),
        operating_profit=is_data.get("operating_profit", {}),
        net_income=is_data.get("net_income", {}),
        ebitda=ebitda,
        operating_cash_flow=cf_data.get("operating_cash_flow", {}),
        capex=cf_data.get("capex", {}),
        free_cash_flow=fcf,
    )


def _extract_ticker(text: str) -> str:
    # KAP PDFs often have the ticker in the header or as "Borsa Kodu: XXXX"
    borsa_match = re.search(r"(?:borsa\s+kodu|ticker)\s*[:\s]+([A-ZÇĞİÖŞÜ]{3,5})\b", text, re.IGNORECASE)
    if borsa_match:
        return borsa_match.group(1).upper()

    # Try to find standalone BIST-style tickers (3-5 uppercase letters at start of text)
    lines = text.strip().split("\n")[:10]
    for line in lines:
        match = re.search(r"\b([A-Z]{3,5})\b", line)
        if match:
            candidate = match.group(1)
            # Filter out common false positives
            if candidate not in ("PDF", "TMS", "TFRS", "SPK", "KAP", "BDDK", "IFRS", "IAS"):
                return candidate

    # Fallback: filename-based extraction happens at the caller level
    match = re.search(r"\b([A-Z]{3,5})\b", text[:500])
    return match.group(1) if match else ""


def _extract_company_name(text: str) -> str:
    patterns = [
        # "XXX Anonim Şirketi" or "XXX A.Ş."
        r"([A-ZÇĞİÖŞÜa-zçğıöşü\s]+?)\s*(?:Anonim\s+Şirketi|A\.Ş\.|A\.S\.)",
        # "Firma: XXX" or "Şirket: XXX"
        r"(?:firma|şirket|company)\s*[:\s]+(.+?)(?:\n|$)",
        r"(.+?)\s+(?:finansal\s+tablolar)",
    ]
    for p in patterns:
        match = re.search(p, text, re.IGNORECASE)
        if match:
            name = match.group(1).strip()
            # Clean up: remove leading numbers, extra whitespace
            name = re.sub(r"^\d+\s*", "", name).strip()
            if 3 < len(name) < 120:
                return name
    return ""


def _extract_period(text: str) -> str:
    # "01.01.2025 - 31.12.2025" style (grab the end date)
    range_match = re.search(
        r"\d{1,2}[./]\d{1,2}[./]\d{4}\s*[-–]\s*(\d{1,2})[./](\d{1,2})[./](\d{4})",
        text,
    )
    if range_match:
        return f"{range_match.group(3)}/{range_match.group(2).zfill(2)}"

    # "31.12.2025" style
    match = re.search(r"(\d{1,2})[./](\d{1,2})[./](\d{4})", text)
    if match:
        return f"{match.group(3)}/{match.group(2).zfill(2)}"

    match = re.search(r"(\d{4})[/](\d{1,2})", text)
    if match:
        return f"{match.group(1)}/{match.group(2).zfill(2)}"
    return ""


def _extract_shares_outstanding(text: str, tables: list[list[list[str]]]) -> float | None:
    """Try to extract total shares from PDF text or tables."""
    # "Ödenmiş Sermaye" or "Çıkarılmış Sermaye" rows often indicate share capital
    share_patterns = [
        r"(?:ödenmiş|çıkarılmış)\s+sermaye\s*[:\s]*([0-9.,]+)",
        r"(?:paid.in|issued)\s+capital\s*[:\s]*([0-9.,]+)",
        r"toplam\s+hisse\s+(?:sayısı|adedi)\s*[:\s]*([0-9.,]+)",
        r"total\s+(?:shares|number\s+of\s+shares)\s*[:\s]*([0-9.,]+)",
    ]
    for p in share_patterns:
        match = re.search(p, text, re.IGNORECASE)
        if match:
            val = _clean_number(match.group(1))
            if val and val > 1000:
                return val

    # Also check tables for "Ödenmiş Sermaye" / shares outstanding lines
    share_table_patterns = [
        r"ödenmiş\s+sermaye",
        r"çıkarılmış\s+sermaye",
        r"paid.in\s+capital",
        r"hisse\s+sayısı",
    ]
    for table in tables:
        for row in table:
            if not row or not row[0]:
                continue
            label = str(row[0]).lower()
            if any(re.search(p, label) for p in share_table_patterns):
                for cell in row[1:]:
                    val = _clean_number(str(cell) if cell else "")
                    if val and val > 1000:
                        return val

    return None


def _compute_ebitda(
    income_data: dict[str, dict[str, float]],
    tables: list[list[list[str]]],
) -> dict[str, float]:
    """Approximate EBITDA = Operating Profit + Depreciation & Amortization."""
    op = income_data.get("operating_profit", {})
    if not op:
        return {}

    da: dict[str, float] = {}
    da_patterns = [
        r"amortisman",
        r"itfa",
        r"depreciation",
        r"amortization",
    ]
    for table in tables:
        if len(table) < 2:
            continue
        header = table[0]
        periods = _extract_periods_from_header(header)
        for row in table[1:]:
            if not row or not row[0]:
                continue
            label = str(row[0]).lower()
            if any(re.search(p, label) for p in da_patterns):
                for i, cell in enumerate(row[1:]):
                    if i < len(periods):
                        num = _clean_number(str(cell) if cell else "")
                        if num is not None:
                            da[periods[i]] = abs(num)

    ebitda = {}
    for period, op_val in op.items():
        da_val = da.get(period, 0)
        ebitda[period] = op_val + da_val

    return ebitda if ebitda else op


def parse_manual_input(data: dict[str, Any]) -> FinancialData:
    """Create FinancialData from manually entered JSON data (for testing)."""
    return FinancialData(**data)
