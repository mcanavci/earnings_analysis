import type { RatioResult } from "../lib/api";
import type { Locale } from "../lib/types";
import { LABELS } from "../lib/types";

interface Props {
  ratios: RatioResult[];
  locale: Locale;
}

const RATING_STYLES = {
  positive: "bg-green-50 text-green-700",
  neutral: "bg-yellow-50 text-yellow-700",
  negative: "bg-red-50 text-red-700",
};

const RATING_DOT = {
  positive: "bg-green-500",
  neutral: "bg-yellow-500",
  negative: "bg-red-500",
};

export default function RatioTable({ ratios, locale }: Props) {
  const t = LABELS[locale];

  return (
    <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-gray-100 text-gray-600 text-xs uppercase tracking-wider">
            <th className="text-left px-4 py-2.5">{t.ratio}</th>
            <th className="text-right px-4 py-2.5">{t.value}</th>
            <th className="text-center px-4 py-2.5 w-12"></th>
          </tr>
        </thead>
        <tbody>
          {ratios.map((r, i) => (
            <tr
              key={r.short_name}
              className={`border-t border-gray-100 ${i % 2 === 0 ? "" : "bg-gray-50/50"}`}
            >
              <td className="px-4 py-2 font-medium text-gray-700">
                {locale === "tr" ? r.name_tr : r.name_en}
              </td>
              <td className="px-4 py-2 text-right font-mono text-gray-900">
                {r.formatted}
              </td>
              <td className="px-4 py-2 text-center">
                {r.value != null && (
                  <span
                    className={`inline-flex items-center justify-center w-6 h-6 rounded-full ${RATING_STYLES[r.rating]}`}
                    title={r.rating}
                  >
                    <span className={`w-2.5 h-2.5 rounded-full ${RATING_DOT[r.rating]}`} />
                  </span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
