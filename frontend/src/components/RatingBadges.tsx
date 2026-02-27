import type { AnalysisResult } from "../lib/api";
import type { Locale } from "../lib/types";
import { LABELS } from "../lib/types";

interface Props {
  result: AnalysisResult;
  locale: Locale;
}

export default function RatingBadges({ result, locale }: Props) {
  const t = LABELS[locale];

  const badges = [
    {
      label: t.positive,
      count: result.positive_count,
      bg: "bg-green-100",
      text: "text-green-800",
      border: "border-green-300",
      dot: "bg-green-500",
    },
    {
      label: t.neutral,
      count: result.neutral_count,
      bg: "bg-yellow-50",
      text: "text-yellow-800",
      border: "border-yellow-300",
      dot: "bg-yellow-500",
    },
    {
      label: t.negative,
      count: result.negative_count,
      bg: "bg-red-50",
      text: "text-red-800",
      border: "border-red-300",
      dot: "bg-red-500",
    },
  ];

  return (
    <div className="flex gap-3">
      {badges.map((b) => (
        <div
          key={b.label}
          className={`flex items-center gap-2 px-4 py-2 rounded-lg border ${b.bg} ${b.border}`}
        >
          <div className={`w-3 h-3 rounded-full ${b.dot}`} />
          <span className={`text-sm font-medium ${b.text}`}>{b.label}</span>
          <span className={`text-2xl font-bold ${b.text}`}>{b.count}</span>
        </div>
      ))}
    </div>
  );
}
