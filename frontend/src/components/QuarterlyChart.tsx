import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import type { QuarterlyMetric } from "../lib/api";
import type { Locale } from "../lib/types";
import { LABELS } from "../lib/types";

interface Props {
  metric: QuarterlyMetric;
  locale: Locale;
}

function formatLargeNumber(val: number): string {
  const abs = Math.abs(val);
  if (abs >= 1_000_000_000) return `${(val / 1_000_000_000).toFixed(1)}B`;
  if (abs >= 1_000_000) return `${(val / 1_000_000).toFixed(1)}M`;
  if (abs >= 1_000) return `${(val / 1_000).toFixed(1)}K`;
  return val.toFixed(0);
}

export default function QuarterlyChart({ metric, locale }: Props) {
  const t = LABELS[locale];
  const title = locale === "tr" ? metric.name_tr : metric.name_en;
  const quarters = [t.q1, t.q2, t.q3, t.q4];

  const data = quarters.map((q, i) => ({
    name: q,
    [t.priorYear]: metric.prior_year[i] ?? 0,
    [t.currentYear]: metric.current_year[i] ?? 0,
  }));

  const yoyColor =
    metric.yoy_change_pct != null
      ? metric.yoy_change_pct >= 0
        ? "text-green-600"
        : "text-red-600"
      : "";

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4">
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-sm font-semibold text-gray-800">{title}</h3>
        {metric.yoy_change_pct != null && (
          <span className={`text-xs font-bold ${yoyColor}`}>
            {metric.yoy_change_pct >= 0 ? "▲" : "▼"}{" "}
            {Math.abs(metric.yoy_change_pct).toFixed(0)}%
          </span>
        )}
      </div>

      <ResponsiveContainer width="100%" height={160}>
        <BarChart data={data} barGap={2}>
          <XAxis dataKey="name" tick={{ fontSize: 10 }} />
          <YAxis
            tick={{ fontSize: 9 }}
            tickFormatter={formatLargeNumber}
            width={50}
          />
          <Tooltip
            formatter={(val) => formatLargeNumber(Number(val))}
            contentStyle={{ fontSize: 11 }}
          />
          <Legend wrapperStyle={{ fontSize: 10 }} />
          <Bar
            dataKey={t.priorYear}
            fill="#F5C242"
            radius={[2, 2, 0, 0]}
          />
          <Bar
            dataKey={t.currentYear}
            fill="#4A90D9"
            radius={[2, 2, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>

      {metric.current_period_value != null && (
        <div className="text-xs text-gray-500 mt-1 text-center">
          {formatLargeNumber(metric.current_period_value)} ₺
        </div>
      )}
    </div>
  );
}
