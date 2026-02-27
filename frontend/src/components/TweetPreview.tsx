import { useState } from "react";
import type { Locale } from "../lib/types";
import { LABELS } from "../lib/types";

interface Props {
  tweetText: string;
  locale: Locale;
}

export default function TweetPreview({ tweetText, locale }: Props) {
  const t = LABELS[locale];
  const [copied, setCopied] = useState(false);
  const [text, setText] = useState(tweetText);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-700">
          {locale === "tr" ? "Tweet Önizleme" : "Tweet Preview"}
        </h3>
        <button
          onClick={handleCopy}
          className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
            copied
              ? "bg-green-100 text-green-700"
              : "bg-gray-100 text-gray-700 hover:bg-gray-200"
          }`}
        >
          {copied
            ? locale === "tr"
              ? "Kopyalandı!"
              : "Copied!"
            : t.copyTweet}
        </button>
      </div>
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={12}
        className="w-full font-mono text-sm text-gray-800 bg-gray-50 border border-gray-200 rounded-lg px-4 py-3 resize-y focus:ring-2 focus:ring-blue-500 focus:border-transparent"
      />
      <div className="text-right text-xs text-gray-400 mt-1">
        {text.length}/280
      </div>
    </div>
  );
}
