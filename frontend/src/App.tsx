import { useState } from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import UploadPage from "./pages/UploadPage";
import DashboardPage from "./pages/DashboardPage";
import type { Locale } from "./lib/types";

export default function App() {
  const [locale, setLocale] = useState<Locale>("tr");

  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50">
        <header className="bg-white border-b border-gray-200 px-6 py-3 flex items-center justify-between">
          <a href="/" className="flex items-center gap-3">
            <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-lg flex items-center justify-center">
              <span className="text-white font-bold text-sm">BA</span>
            </div>
            <span className="text-lg font-semibold text-gray-800">
              {locale === "tr" ? "Bilanço Analiz" : "Earnings Analysis"}
            </span>
          </a>
          <button
            onClick={() => setLocale((l) => (l === "tr" ? "en" : "tr"))}
            className="px-3 py-1.5 text-sm font-medium border border-gray-300 rounded-md hover:bg-gray-50 transition-colors"
          >
            {locale === "tr" ? "🇬🇧 EN" : "🇹🇷 TR"}
          </button>
        </header>

        <Routes>
          <Route path="/" element={<UploadPage locale={locale} />} />
          <Route path="/report/:reportId" element={<DashboardPage locale={locale} />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}
