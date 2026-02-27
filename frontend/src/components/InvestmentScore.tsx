import type { Locale } from "../lib/types";
import { LABELS } from "../lib/types";

interface Props {
  score: number;
  locale: Locale;
}

export default function InvestmentScore({ score, locale }: Props) {
  const t = LABELS[locale];

  const color =
    score >= 60 ? "text-green-600 border-green-300 bg-green-50" :
    score >= 40 ? "text-yellow-600 border-yellow-300 bg-yellow-50" :
    "text-red-600 border-red-300 bg-red-50";

  return (
    <div className={`flex items-center gap-3 px-5 py-3 rounded-xl border-2 ${color}`}>
      <span className="text-sm font-medium opacity-80">{t.investmentScore}</span>
      <span className="text-3xl font-bold">%{score.toFixed(0)}</span>
    </div>
  );
}
