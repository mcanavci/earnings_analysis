from __future__ import annotations

from models.schemas import AnalysisResult, Locale


def _sector_hashtags(sector: str) -> str:
    words = sector.lower().replace("-", " ").replace("–", " ").split()
    tags = [f"#{w}" for w in words if len(w) > 2]
    return " ".join(tags)


def generate_tweet(result: AnalysisResult) -> str:
    """Generate a tweet-style text summary of the analysis."""
    if result.locale == Locale.TR:
        return _generate_turkish(result)
    return _generate_english(result)


def _generate_turkish(r: AnalysisResult) -> str:
    sector_tags = _sector_hashtags(r.sector_tr)

    lines = [
        f"☀️ #{r.ticker} {r.period} Dönemi Bilanço Özeti",
        "",
        f"🟢 Olumlu : {r.positive_count}",
        f"🟡 Nötr : {r.neutral_count}",
        f"🔴 Olumsuz : {r.negative_count}",
        "",
        f"🎯 Yatırım Puanı : % {r.investment_score:.0f}",
        "",
        f"#rasyoanaliz {sector_tags}",
        "",
        f"#olumlu{r.positive_count} #nötr{r.neutral_count} #olumsuz{r.negative_count}",
        "",
        "#borsa #bist #bist100 #endeks #halkaarz #bofa #bilaco #viop #xu100",
    ]
    return "\n".join(lines)


def _generate_english(r: AnalysisResult) -> str:
    sector_tags = _sector_hashtags(r.sector_en)

    lines = [
        f"☀️ #{r.ticker} {r.period} Period Balance Sheet Summary",
        "",
        f"🟢 Positive : {r.positive_count}",
        f"🟡 Neutral : {r.neutral_count}",
        f"🔴 Negative : {r.negative_count}",
        "",
        f"🎯 Investment Score : {r.investment_score:.0f}%",
        "",
        f"#ratioanalysis {sector_tags}",
        "",
        f"#positive{r.positive_count} #neutral{r.neutral_count} #negative{r.negative_count}",
        "",
        "#stockmarket #bist #earnings #fundamentals",
    ]
    return "\n".join(lines)
