import { useEffect, useState, useRef } from "react";
import { useParams } from "react-router-dom";
import { getReport, getReportImageUrl, type AnalysisResult } from "../lib/api";
import { LABELS, type Locale } from "../lib/types";
import RatingBadges from "../components/RatingBadges";
import InvestmentScore from "../components/InvestmentScore";
import RatioTable from "../components/RatioTable";
import QuarterlyChart from "../components/QuarterlyChart";
import TweetPreview from "../components/TweetPreview";
import CompanyHeader from "../components/CompanyHeader";
import { toPng } from "html-to-image";

export default function DashboardPage({ locale }: { locale: Locale }) {
  const { reportId } = useParams<{ reportId: string }>();
  const t = LABELS[locale];
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);
  const dashRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!reportId) return;
    getReport(reportId)
      .then(setResult)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [reportId]);

  const handleDownloadPng = async () => {
    if (!dashRef.current) return;
    try {
      const url = await toPng(dashRef.current, {
        backgroundColor: "#FAFAF8",
        pixelRatio: 2,
      });
      const link = document.createElement("a");
      link.download = `${result?.ticker || "report"}_${result?.period || ""}.png`;
      link.href = url;
      link.click();
    } catch (err) {
      console.error("PNG export failed:", err);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="animate-spin rounded-full h-12 w-12 border-4 border-blue-500 border-t-transparent" />
      </div>
    );
  }

  if (!result) {
    return (
      <div className="text-center py-20 text-gray-500">
        {locale === "tr" ? "Rapor bulunamadı" : "Report not found"}
      </div>
    );
  }

  return (
    <div className="max-w-[1400px] mx-auto px-4 py-6 space-y-4">
      {/* Action bar */}
      <div className="flex items-center justify-between">
        <a
          href="/"
          className="text-sm text-blue-600 hover:underline"
        >
          ← {locale === "tr" ? "Yeni Analiz" : "New Analysis"}
        </a>
        <div className="flex gap-2">
          <button
            onClick={handleDownloadPng}
            className="px-4 py-2 text-sm bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors"
          >
            {t.downloadPng}
          </button>
          {reportId && (
            <a
              href={getReportImageUrl(reportId)}
              target="_blank"
              rel="noreferrer"
              className="px-4 py-2 text-sm bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition-colors"
            >
              {locale === "tr" ? "Sunucu PNG" : "Server PNG"}
            </a>
          )}
        </div>
      </div>

      {/* Dashboard card */}
      <div
        ref={dashRef}
        className="bg-[#FAFAF8] border border-gray-200 rounded-xl p-6 space-y-6"
      >
        {/* Header row */}
        <CompanyHeader result={result} locale={locale} />

        {/* Ratings + Score row */}
        <div className="flex flex-wrap items-center gap-6">
          <RatingBadges result={result} locale={locale} />
          <InvestmentScore score={result.investment_score} locale={locale} />
        </div>

        {/* Main content: ratios table + charts */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Ratios table */}
          <div className="lg:col-span-5">
            <RatioTable ratios={result.ratios} locale={locale} />
          </div>

          {/* Charts grid */}
          <div className="lg:col-span-7 grid grid-cols-1 md:grid-cols-2 gap-4">
            {result.quarterly_metrics.slice(0, 6).map((m, i) => (
              <QuarterlyChart key={i} metric={m} locale={locale} />
            ))}
          </div>
        </div>
      </div>

      {/* Tweet preview */}
      <TweetPreview tweetText={result.tweet_text} locale={locale} />
    </div>
  );
}
