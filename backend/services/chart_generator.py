from __future__ import annotations

import io
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from models.schemas import AnalysisResult, Locale, QuarterlyMetric

QUARTER_LABELS_TR = ["1.Çeyrek", "2.Çeyrek", "3.Çeyrek", "4.Çeyrek"]
QUARTER_LABELS_EN = ["Q1", "Q2", "Q3", "Q4"]

COLOR_CURRENT = "#4A90D9"
COLOR_PRIOR = "#F5C242"
COLOR_BG = "#FAFAF8"


def _fmt_large_number(val: float) -> str:
    """Format large numbers for axis labels."""
    abs_val = abs(val)
    if abs_val >= 1_000_000_000:
        return f"{val / 1_000_000_000:.1f}B"
    if abs_val >= 1_000_000:
        return f"{val / 1_000_000:.1f}M"
    if abs_val >= 1_000:
        return f"{val / 1_000:.1f}K"
    return f"{val:.0f}"


def _build_quarterly_values(metric: QuarterlyMetric) -> tuple[list[float], list[float]]:
    current = [v or 0 for v in metric.current_year[:4]]
    prior = [v or 0 for v in metric.prior_year[:4]]
    while len(current) < 4:
        current.append(0)
    while len(prior) < 4:
        prior.append(0)
    return current, prior


def generate_dashboard_image(result: AnalysisResult) -> bytes:
    """Generate a full dashboard PNG matching the BilancoAnaliz34 style."""
    is_tr = result.locale == Locale.TR
    q_labels = QUARTER_LABELS_TR if is_tr else QUARTER_LABELS_EN

    fig = plt.figure(figsize=(18, 12), facecolor=COLOR_BG)
    fig.suptitle(
        f"{result.ticker} - {result.company_name}",
        fontsize=16,
        fontweight="bold",
        y=0.98,
    )

    # Add subtitle with period and sector
    sector = result.sector_tr if is_tr else result.sector_en
    fig.text(
        0.5, 0.95,
        f"{result.period} | {sector}",
        ha="center", fontsize=11, color="#666",
    )

    # Ratings summary box
    ax_info = fig.add_axes([0.02, 0.82, 0.25, 0.10])
    ax_info.axis("off")
    pos_label = "Olumlu" if is_tr else "Positive"
    neu_label = "Nötr" if is_tr else "Neutral"
    neg_label = "Olumsuz" if is_tr else "Negative"
    score_label = "Yatırım Puanı" if is_tr else "Investment Score"

    info_text = (
        f"🟢 {pos_label}: {result.positive_count}    "
        f"🟡 {neu_label}: {result.neutral_count}    "
        f"🔴 {neg_label}: {result.negative_count}\n"
        f"🎯 {score_label}: %{result.investment_score:.0f}"
    )
    ax_info.text(0, 0.5, info_text, fontsize=12, va="center", fontfamily="sans-serif")

    # Price info
    ax_price = fig.add_axes([0.30, 0.82, 0.25, 0.10])
    ax_price.axis("off")
    price_label = "Hisse Fiyatı" if is_tr else "Stock Price"
    change_1y = "1 Yıllık Artış" if is_tr else "1Y Change"
    change_p = "Son Dönem Artış" if is_tr else "Period Change"
    price_text = f"{price_label}: {result.stock_price or '-'} ₺"
    if result.price_change_1y_pct is not None:
        price_text += f"\n{change_1y}: {result.price_change_1y_pct:.0f}%"
    if result.price_change_period_pct is not None:
        price_text += f"  |  {change_p}: {result.price_change_period_pct:.0f}%"
    ax_price.text(0, 0.5, price_text, fontsize=11, va="center")

    # Ratios table
    ax_table = fig.add_axes([0.02, 0.02, 0.35, 0.78])
    ax_table.axis("off")

    table_data = []
    cell_colors = []
    for r in result.ratios:
        name = r.name_tr if is_tr else r.name_en
        color = "#E8F5E9" if r.rating.value == "positive" else (
            "#FFEBEE" if r.rating.value == "negative" else "#FFF8E1"
        )
        table_data.append([name, r.formatted, r.rating.value[0].upper()])
        cell_colors.append([color, color, color])

    if table_data:
        header_tr = ["Rasyo", "Değer", ""]
        header_en = ["Ratio", "Value", ""]
        header = header_tr if is_tr else header_en

        tbl = ax_table.table(
            cellText=table_data,
            colLabels=header,
            cellColours=cell_colors,
            colColours=["#E0E0E0"] * 3,
            cellLoc="center",
            loc="upper left",
            colWidths=[0.45, 0.35, 0.15],
        )
        tbl.auto_set_font_size(False)
        tbl.set_fontsize(9)
        tbl.scale(1, 1.4)

    # Quarterly bar charts (2x3 grid on the right side)
    metrics = result.quarterly_metrics[:6]
    chart_positions = [
        [0.42, 0.55, 0.26, 0.22],
        [0.72, 0.55, 0.26, 0.22],
        [0.42, 0.30, 0.26, 0.22],
        [0.72, 0.30, 0.26, 0.22],
        [0.42, 0.04, 0.26, 0.22],
        [0.72, 0.04, 0.26, 0.22],
    ]

    for i, metric in enumerate(metrics):
        if i >= len(chart_positions):
            break

        ax = fig.add_axes(chart_positions[i])
        current, prior = _build_quarterly_values(metric)

        x = range(4)
        bar_width = 0.35
        bars_prior = ax.bar(
            [xi - bar_width / 2 for xi in x], prior,
            bar_width, label="Önceki Yıl" if is_tr else "Prior Year",
            color=COLOR_PRIOR, alpha=0.8,
        )
        bars_current = ax.bar(
            [xi + bar_width / 2 for xi in x], current,
            bar_width, label="Güncel Yıl" if is_tr else "Current Year",
            color=COLOR_CURRENT, alpha=0.8,
        )

        title = metric.name_tr if is_tr else metric.name_en
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_xticks(list(x))
        ax.set_xticklabels(q_labels, fontsize=7)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: _fmt_large_number(v)))
        ax.tick_params(axis="y", labelsize=7)
        ax.legend(fontsize=6, loc="upper left")

        if metric.yoy_change_pct is not None:
            change_color = "#2E7D32" if metric.yoy_change_pct >= 0 else "#C62828"
            sign = "+" if metric.yoy_change_pct >= 0 else ""
            ax.text(
                0.98, 0.95,
                f"{sign}{metric.yoy_change_pct:.0f}%",
                transform=ax.transAxes,
                fontsize=9, fontweight="bold",
                color=change_color,
                ha="right", va="top",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8),
            )

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor=COLOR_BG)
    plt.close(fig)
    buf.seek(0)
    return buf.read()
