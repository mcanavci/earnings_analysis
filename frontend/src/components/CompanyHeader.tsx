import type { AnalysisResult } from "../lib/api";
import type { Locale } from "../lib/types";
import { LABELS } from "../lib/types";

interface Props {
  result: AnalysisResult;
  locale: Locale;
}

export default function CompanyHeader({ result, locale }: Props) {
  const t = LABELS[locale];
  const sector = locale === "tr" ? result.sector_tr : result.sector_en;

  return (
    <div className="flex flex-wrap items-start justify-between gap-4">
      <div className="flex items-center gap-4">
        <div className="w-14 h-14 bg-gradient-to-br from-amber-400 to-amber-600 rounded-xl flex items-center justify-center text-white font-bold text-lg shadow-sm">
          {result.ticker.slice(0, 2)}
        </div>
        <div>
          <div className="flex items-center gap-3">
            <span className="text-xs font-medium text-gray-500 uppercase tracking-wider">
              {locale === "tr" ? "Hisse" : "Ticker"}
            </span>
            <span className="font-bold text-lg text-gray-900">{result.ticker}</span>
          </div>
          <div className="flex items-center gap-3 text-sm text-gray-600">
            <span className="font-medium">{result.company_name || "-"}</span>
          </div>
          {sector && (
            <div className="text-xs text-gray-500 mt-0.5">
              {t.sector}: {sector}
            </div>
          )}
        </div>
      </div>

      <div className="text-right text-sm space-y-1">
        <div className="text-gray-500">
          {t.period}: <span className="font-semibold text-gray-800">{result.period}</span>
        </div>
        {result.stock_price != null && (
          <div className="text-gray-500">
            {locale === "tr" ? "Hisse Fiyatı" : "Price"}:{" "}
            <span className="font-semibold text-gray-800">{result.stock_price} ₺</span>
          </div>
        )}
        {result.price_change_1y_pct != null && (
          <div>
            <span className="text-xs text-gray-500">1Y: </span>
            <span
              className={`text-sm font-semibold ${
                result.price_change_1y_pct >= 0 ? "text-green-600" : "text-red-600"
              }`}
            >
              {result.price_change_1y_pct >= 0 ? "+" : ""}
              {result.price_change_1y_pct.toFixed(0)}%
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
