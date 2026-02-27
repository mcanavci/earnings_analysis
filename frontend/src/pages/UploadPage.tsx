import { useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { useDropzone } from "react-dropzone";
import { analyzeFile } from "../lib/api";
import { LABELS, type Locale } from "../lib/types";

export default function UploadPage({ locale }: { locale: Locale }) {
  const t = LABELS[locale];
  const nav = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [ticker, setTicker] = useState("");
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [stockPrice, setStockPrice] = useState("");
  const [shares, setShares] = useState("");
  const [sectorTr, setSectorTr] = useState("");
  const [sectorEn, setSectorEn] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const onDrop = useCallback((files: File[]) => {
    if (files.length > 0) setFile(files[0]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "application/pdf": [".pdf"] },
    maxFiles: 1,
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError(locale === "tr" ? "PDF dosyası gerekli" : "PDF file is required");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const res = await analyzeFile(file, {
        ticker: ticker.trim() || undefined,
        stockPrice: stockPrice ? parseFloat(stockPrice) : undefined,
        sharesOutstanding: shares ? parseFloat(shares) : undefined,
        sectorTr: sectorTr || undefined,
        sectorEn: sectorEn || undefined,
        locale,
      });
      nav(`/report/${res.report_id}`);
    } catch (err: any) {
      const msg =
        err?.response?.data?.error ||
        err?.response?.data?.detail ||
        err.message ||
        "Analysis failed";
      setError(msg);
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-4 py-12">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">{t.title}</h1>
        <p className="text-gray-500">
          {locale === "tr"
            ? "KAP finansal tablolarını yükleyin — hisse kodu, fiyat ve sektör otomatik algılanır"
            : "Upload KAP financial statements — ticker, price, and sector auto-detected"}
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Dropzone */}
        <div
          {...getRootProps()}
          className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors ${
            isDragActive
              ? "border-blue-400 bg-blue-50"
              : file
              ? "border-green-400 bg-green-50"
              : "border-gray-300 hover:border-gray-400"
          }`}
        >
          <input {...getInputProps()} />
          {file ? (
            <div className="space-y-1">
              <div className="text-green-600 text-4xl">✓</div>
              <p className="font-medium text-gray-800">{file.name}</p>
              <p className="text-sm text-gray-500">
                {(file.size / 1024 / 1024).toFixed(2)} MB
              </p>
            </div>
          ) : (
            <div className="space-y-2">
              <div className="text-gray-400 text-4xl">📄</div>
              <p className="text-gray-600">{t.dropzone}</p>
              <p className="text-xs text-gray-400">
                {locale === "tr"
                  ? "Hisse kodu ve fiyat bilgisi otomatik çekilir"
                  : "Ticker and price info fetched automatically"}
              </p>
            </div>
          )}
        </div>

        {/* Auto-detect notice */}
        <div className="bg-blue-50 border border-blue-200 rounded-lg px-4 py-3 text-sm text-blue-700">
          {locale === "tr"
            ? "💡 Hisse kodu PDF'den algılanır, fiyat ve hisse adedi Yahoo Finance'ten çekilir. Gerekirse aşağıdan manuel girebilirsiniz."
            : "💡 Ticker is detected from PDF, price and shares fetched from Yahoo Finance. You can override below if needed."}
        </div>

        {/* Toggle advanced */}
        <button
          type="button"
          onClick={() => setShowAdvanced(!showAdvanced)}
          className="text-sm text-gray-500 hover:text-gray-700 flex items-center gap-1"
        >
          <span className={`transition-transform ${showAdvanced ? "rotate-90" : ""}`}>▶</span>
          {locale === "tr" ? "Manuel Düzenleme (opsiyonel)" : "Manual Override (optional)"}
        </button>

        {showAdvanced && (
          <div className="space-y-4 bg-gray-50 rounded-lg p-4 border border-gray-200">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  {t.ticker}
                </label>
                <input
                  type="text"
                  value={ticker}
                  onChange={(e) => setTicker(e.target.value.toUpperCase())}
                  placeholder={locale === "tr" ? "Otomatik algılanır" : "Auto-detected"}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  {t.stockPrice}
                </label>
                <input
                  type="number"
                  step="0.01"
                  value={stockPrice}
                  onChange={(e) => setStockPrice(e.target.value)}
                  placeholder={locale === "tr" ? "Yahoo Finance'ten çekilir" : "Fetched from Yahoo"}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  {t.shares}
                </label>
                <input
                  type="number"
                  value={shares}
                  onChange={(e) => setShares(e.target.value)}
                  placeholder={locale === "tr" ? "Otomatik" : "Auto"}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  {t.sectorTr}
                </label>
                <input
                  type="text"
                  value={sectorTr}
                  onChange={(e) => setSectorTr(e.target.value)}
                  placeholder={locale === "tr" ? "Otomatik" : "Auto"}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                />
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                {t.sectorEn}
              </label>
              <input
                type="text"
                value={sectorEn}
                onChange={(e) => setSectorEn(e.target.value)}
                placeholder={locale === "tr" ? "Otomatik" : "Auto"}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
              />
            </div>
          </div>
        )}

        {error && (
          <div className="text-red-600 text-sm bg-red-50 rounded-lg px-4 py-2">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={loading || !file}
          className="w-full bg-blue-600 text-white py-3 rounded-lg font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {loading ? (
            <span className="flex items-center justify-center gap-2">
              <span className="animate-spin h-4 w-4 border-2 border-white border-t-transparent rounded-full" />
              {t.analyzing}
            </span>
          ) : (
            t.analyze
          )}
        </button>
      </form>
    </div>
  );
}
