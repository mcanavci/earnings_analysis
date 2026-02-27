import axios from "axios";

const api = axios.create({ baseURL: "/api" });

export interface RatioResult {
  name_tr: string;
  name_en: string;
  short_name: string;
  value: number | null;
  formatted: string;
  rating: "positive" | "neutral" | "negative";
  quarters: Record<string, number | null>;
}

export interface QuarterlyMetric {
  name_tr: string;
  name_en: string;
  current_year: (number | null)[];
  prior_year: (number | null)[];
  yoy_change_pct: number | null;
  current_period_value: number | null;
  prior_period_value: number | null;
}

export interface AnalysisResult {
  ticker: string;
  company_name: string;
  sector_tr: string;
  sector_en: string;
  period: string;
  stock_price: number | null;
  price_change_1y_pct: number | null;
  price_change_period_pct: number | null;
  ratios: RatioResult[];
  positive_count: number;
  neutral_count: number;
  negative_count: number;
  investment_score: number;
  quarterly_metrics: QuarterlyMetric[];
  tweet_text: string;
  locale: "tr" | "en";
}

export interface AutoDetected {
  ticker: string;
  company_name: string;
  period: string;
  stock_price: number | null;
  shares_outstanding: number | null;
  sector_tr: string;
  sector_en: string;
  stock_fetched: boolean;
}

export interface AnalyzeResponse {
  report_id: string;
  result: AnalysisResult;
  auto_detected: AutoDetected;
}

export async function analyzeFile(
  file: File,
  opts: {
    ticker?: string;
    stockPrice?: number;
    sharesOutstanding?: number;
    sectorTr?: string;
    sectorEn?: string;
    locale?: string;
  } = {}
): Promise<AnalyzeResponse> {
  const form = new FormData();
  form.append("file", file);
  if (opts.ticker) form.append("ticker", opts.ticker);
  if (opts.stockPrice != null) form.append("stock_price", String(opts.stockPrice));
  if (opts.sharesOutstanding != null) form.append("shares_outstanding", String(opts.sharesOutstanding));
  if (opts.sectorTr) form.append("sector_tr", opts.sectorTr);
  if (opts.sectorEn) form.append("sector_en", opts.sectorEn);
  form.append("locale", opts.locale || "tr");

  const res = await api.post("/analyze", form);
  return res.data;
}

export async function getReport(reportId: string): Promise<AnalysisResult> {
  const res = await api.get(`/report/${reportId}`);
  return res.data.result;
}

export function getReportImageUrl(reportId: string): string {
  return `/api/report/${reportId}/image`;
}

export interface StockInfoResponse {
  price: number;
  shares_outstanding: number;
  market_cap: number;
  company_name: string;
  sector_tr: string;
  sector_en: string;
  price_change_1y_pct: number | null;
  price_change_period_pct: number | null;
}

export async function fetchStockInfo(ticker: string): Promise<StockInfoResponse | null> {
  try {
    const res = await api.post(`/stock-info/${ticker}`);
    return res.data;
  } catch {
    return null;
  }
}
