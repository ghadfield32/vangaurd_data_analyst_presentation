"""
build_deck.py — generates E15_Mobile_Delivery_Analysis.pptx

Chart palette mirrors Sporting KC brand: navy (#003087) and gold (#C9A84C),
with steel blue (#2E75B6) as the primary data colour on a clean white background.

Run:
    uv run python -m e15.pipelines.build_deck

Then export to PDF via PowerPoint / LibreOffice.
"""

import argparse
import sys
import warnings
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

from e15.config.paths import FIGURES_DIR, GOLD_DIR, REPORTS_DIR, SILVER_DIR, ensure_project_directories
from e15.io.data_io import load_parquet

sys.stdout.reconfigure(encoding="utf-8")
matplotlib.use("Agg")
warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# Brand palette
# ---------------------------------------------------------------------------
NAVY = "#003087"
GOLD = "#C9A84C"
STEEL = "#2E75B6"
AMBER = "#F59B00"
LIGHT_GRAY = "#F2F2F2"
MID_GRAY = "#BFBFBF"
DARK_TEXT = "#1A1A2E"
WHITE = "#FFFFFF"

# ---------------------------------------------------------------------------
# Slide dimensions: 13.33" x 7.5" (widescreen 16:9)
# ---------------------------------------------------------------------------
SLIDE_W = Inches(13.33)
SLIDE_H = Inches(7.5)

DPI = 150  # chart resolution


# ---------------------------------------------------------------------------
# Matplotlib global style
# ---------------------------------------------------------------------------
def _apply_chart_style(ax: plt.Axes) -> None:
    ax.set_facecolor(WHITE)
    ax.figure.patch.set_facecolor(WHITE)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(MID_GRAY)
    ax.spines["bottom"].set_color(MID_GRAY)
    ax.tick_params(colors=DARK_TEXT, labelsize=9)
    ax.xaxis.label.set_color(DARK_TEXT)
    ax.yaxis.label.set_color(DARK_TEXT)
    ax.title.set_color(DARK_TEXT)


# ---------------------------------------------------------------------------
# Chart builders — each returns a saved PNG Path
# ---------------------------------------------------------------------------

def _chart_demand_over_time(kpi_trend: pd.DataFrame, figures_dir: Path) -> Path:
    """Slide 3: dual-axis bar (volume) + line (median delivery time)."""
    fig, ax1 = plt.subplots(figsize=(10, 4.5))
    ax2 = ax1.twinx()

    x = range(len(kpi_trend))
    bars = ax1.bar(x, kpi_trend["order_count"], color=STEEL, alpha=0.85, label="Orders (15-min window)", zorder=2)
    line, = ax2.plot(x, kpi_trend["median_min"], color=AMBER, linewidth=2.5, marker="o",
                     markersize=5, label="Median Delivery (min)", zorder=3)

    # X-axis labels — show every 4th to avoid crowding
    labels = kpi_trend["time_bin_label"].tolist()
    step = max(1, len(labels) // 8)
    ax1.set_xticks(list(x)[::step])
    ax1.set_xticklabels(labels[::step], rotation=30, ha="right", fontsize=8)

    ax1.set_ylabel("Orders Submitted", color=DARK_TEXT, fontsize=10)
    ax2.set_ylabel("Median Delivery (min)", color=AMBER, fontsize=10)
    ax2.yaxis.label.set_color(AMBER)
    ax2.tick_params(axis="y", colors=AMBER)
    ax2.spines["right"].set_color(AMBER)

    _apply_chart_style(ax1)
    ax2.set_facecolor(WHITE)
    ax2.spines["top"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["bottom"].set_visible(False)

    # Shade game phases
    ax1.axvspan(-0.5, kpi_trend.index[kpi_trend["time_bin_label"].str.contains("01:20") == False].min() - 0.5
                if any(kpi_trend["time_bin_label"].str.contains("01:20")) else 0,
                alpha=0.0)  # placeholder — phase shading handled by annotation

    lines = [bars, line]
    labels_legend = ["Orders (15-min window)", "Median Delivery (min)"]
    ax1.legend([bars, line], labels_legend, loc="upper right", fontsize=9,
               framealpha=0.9, facecolor=WHITE)

    ax1.set_title("Demand & Delivery Time by 15-Minute Window", fontsize=12, fontweight="bold",
                  color=DARK_TEXT, pad=10)
    fig.tight_layout()

    path = figures_dir / "fig_demand_trend.png"
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor=WHITE)
    plt.close(fig)
    return path


def _chart_service_level(kpi_overall: pd.Series, silver: pd.DataFrame, figures_dir: Path) -> Path:
    """Slide 4: service-level band bars + delivery distribution violin."""
    fig, (ax_bands, ax_violin) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1.4, 1]})

    # Left: service-level bands
    labels = ["Within 10 min", "Within 15 min", "Within 20 min"]
    values = [
        kpi_overall["pct_within_10"] * 100,
        kpi_overall["pct_within_15"] * 100,
        kpi_overall["pct_within_20"] * 100,
    ]
    colors = [NAVY, STEEL, MID_GRAY]
    bars = ax_bands.barh(labels, values, color=colors, edgecolor=WHITE, height=0.55)
    for bar, val in zip(bars, values):
        ax_bands.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                      f"{val:.1f}%", va="center", fontsize=10, fontweight="bold", color=DARK_TEXT)
    ax_bands.set_xlim(0, 105)
    ax_bands.set_xlabel("% of Orders", fontsize=10)
    ax_bands.set_title("Service-Level Performance", fontsize=11, fontweight="bold", color=DARK_TEXT)
    ax_bands.axvline(80, color=AMBER, linewidth=1.2, linestyle="--", alpha=0.7, label="80% target (illustrative)")
    ax_bands.legend(fontsize=8)
    _apply_chart_style(ax_bands)

    # Right: delivery time distribution (box + strip)
    dm = silver["delivery_min"].dropna()
    ax_violin.boxplot(dm, vert=True, patch_artist=True,
                      boxprops=dict(facecolor=STEEL, alpha=0.6),
                      medianprops=dict(color=AMBER, linewidth=2),
                      whiskerprops=dict(color=MID_GRAY),
                      capprops=dict(color=MID_GRAY),
                      flierprops=dict(marker="o", markerfacecolor=NAVY, markersize=3, alpha=0.4),
                      widths=0.4)
    ax_violin.set_ylabel("Delivery Time (min)", fontsize=10)
    ax_violin.set_xticks([])
    ax_violin.set_title("Distribution", fontsize=11, fontweight="bold", color=DARK_TEXT)
    # Annotate key percentiles
    for pct, label_text in [(0.50, "Median"), (0.90, "P90")]:
        v = dm.quantile(pct)
        ax_violin.axhline(v, color=AMBER if pct == 0.90 else NAVY, linewidth=1.2, linestyle=":")
        ax_violin.text(1.35, v, f"{label_text} {v:.0f} min", va="center", fontsize=8, color=DARK_TEXT)
    _apply_chart_style(ax_violin)

    fig.tight_layout()
    path = figures_dir / "fig_service_level.png"
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor=WHITE)
    plt.close(fig)
    return path


def _chart_vendor_performance(kpi_vendor: pd.DataFrame, figures_dir: Path) -> Path:
    """Slide 5: vendor comparison — P90 bars with order count overlay."""
    df = kpi_vendor.sort_values("p90_min", ascending=True).copy()

    fig, ax = plt.subplots(figsize=(10, 4.5))
    colors = [NAVY if v == "Dave" else STEEL for v in df["Vendor"]]
    bars = ax.barh(df["Vendor"], df["p90_min"], color=colors, edgecolor=WHITE, height=0.55)

    # Annotate with P90 value and order count
    for bar, row in zip(bars, df.itertuples()):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                f"P90: {row.p90_min:.0f} min  ({row.order_count} orders)",
                va="center", fontsize=9, color=DARK_TEXT)

    ax.set_xlabel("P90 Delivery Time (min)", fontsize=10)
    ax.set_title("Vendor Territory Performance (P90 Delivery Time)", fontsize=12,
                 fontweight="bold", color=DARK_TEXT, pad=10)

    # Dave annotation
    dave_p90 = float(df.loc[df["Vendor"] == "Dave", "p90_min"].values[0])
    ax.axvline(dave_p90, color=AMBER, linewidth=1.5, linestyle="--", alpha=0.5)

    _apply_chart_style(ax)
    ax.set_xlim(0, df["p90_min"].max() * 1.35)
    fig.tight_layout()

    path = figures_dir / "fig_vendor_performance.png"
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor=WHITE)
    plt.close(fig)
    return path


def _chart_item_complexity(kpi_item: pd.DataFrame, figures_dir: Path) -> Path:
    """Slide 6: item bucket vs delivery time + order count."""
    fig, ax1 = plt.subplots(figsize=(9, 4.2))
    ax2 = ax1.twinx()

    x = np.arange(len(kpi_item))
    width = 0.4

    bars_mean = ax1.bar(x - width / 2, kpi_item["mean_min"], width=width, color=STEEL,
                        label="Mean delivery (min)", alpha=0.9)
    bars_p90 = ax1.bar(x + width / 2, kpi_item["p90_min"], width=width, color=NAVY,
                       label="P90 delivery (min)", alpha=0.9)
    ax2.plot(x, kpi_item["order_count"], color=AMBER, linewidth=2.5, marker="D",
             markersize=7, label="Order count", zorder=5)

    ax1.set_xticks(x)
    ax1.set_xticklabels(kpi_item["item_bucket"].astype(str), fontsize=10)
    ax1.set_xlabel("Order Size", fontsize=10)
    ax1.set_ylabel("Delivery Time (min)", fontsize=10)
    ax2.set_ylabel("Order Count", color=AMBER, fontsize=10)
    ax2.tick_params(axis="y", colors=AMBER)
    ax2.spines["right"].set_color(AMBER)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=9, framealpha=0.9)

    ax1.set_title("Delivery Time by Order Size", fontsize=12, fontweight="bold", color=DARK_TEXT, pad=10)
    _apply_chart_style(ax1)
    ax2.set_facecolor(WHITE)
    ax2.spines["top"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["bottom"].set_visible(False)

    fig.tight_layout()
    path = figures_dir / "fig_item_complexity.png"
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor=WHITE)
    plt.close(fig)
    return path


def _chart_game_phase(kpi_phase: pd.DataFrame, figures_dir: Path) -> Path:
    """Game phase chart used inside slide 3 caption or as supplementary."""
    fig, ax = plt.subplots(figsize=(9, 3.8))
    x = np.arange(len(kpi_phase))
    ax.bar(x, kpi_phase["order_count"], color=STEEL, alpha=0.85, label="Orders")
    ax2 = ax.twinx()
    ax2.plot(x, kpi_phase["median_min"], color=AMBER, linewidth=2.5, marker="o",
             markersize=7, label="Median delivery (min)")
    ax.set_xticks(x)
    ax.set_xticklabels(kpi_phase["game_phase"].astype(str), fontsize=9)
    ax.set_ylabel("Orders", fontsize=10)
    ax2.set_ylabel("Median Delivery (min)", color=AMBER, fontsize=10)
    ax2.tick_params(axis="y", colors=AMBER)
    ax2.spines["right"].set_color(AMBER)
    ax.set_title("Demand & Delivery Time by Game Phase", fontsize=11, fontweight="bold",
                 color=DARK_TEXT, pad=8)
    _apply_chart_style(ax)
    ax2.set_facecolor(WHITE)
    ax2.spines["top"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["bottom"].set_visible(False)
    lines1, lbs1 = ax.get_legend_handles_labels()
    lines2, lbs2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, lbs1 + lbs2, loc="upper right", fontsize=9)
    fig.tight_layout()
    path = figures_dir / "fig_game_phase.png"
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor=WHITE)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# PPTX helpers
# ---------------------------------------------------------------------------

def _new_presentation() -> Presentation:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    return prs


def _blank_slide(prs: Presentation):
    blank_layout = prs.slide_layouts[6]  # completely blank
    return prs.slides.add_slide(blank_layout)


def _add_rect(slide, left, top, width, height, fill_hex: str, alpha: int = 255):
    shape = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        left, top, width, height,
    )
    shape.line.fill.background()
    fill = shape.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor.from_string(fill_hex.lstrip("#"))
    return shape


def _add_text_box(slide, text: str, left, top, width, height,
                  font_size: int = 12, bold: bool = False,
                  color_hex: str = DARK_TEXT, align=PP_ALIGN.LEFT,
                  italic: bool = False, wrap: bool = True):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = RGBColor.from_string(color_hex.lstrip("#"))
    return txBox


def _add_image(slide, img_path: Path, left, top, width, height=None):
    if height is not None:
        slide.shapes.add_picture(str(img_path), left, top, width, height)
    else:
        slide.shapes.add_picture(str(img_path), left, top, width)


def _slide_header(slide, title: str, subtitle: str = ""):
    """Navy header bar with title + optional subtitle."""
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(1.15), NAVY)
    _add_text_box(slide, title, Inches(0.35), Inches(0.12), Inches(12), Inches(0.55),
                  font_size=22, bold=True, color_hex=WHITE, align=PP_ALIGN.LEFT)
    if subtitle:
        _add_text_box(slide, subtitle, Inches(0.35), Inches(0.65), Inches(11), Inches(0.42),
                      font_size=12, bold=False, color_hex=GOLD, align=PP_ALIGN.LEFT)


def _kpi_box(slide, label: str, value: str, left, top, width=Inches(2.4), height=Inches(1.0)):
    """Coloured KPI tile."""
    _add_rect(slide, left, top, width, height, NAVY)
    _add_text_box(slide, value, left + Inches(0.1), top + Inches(0.05), width - Inches(0.2), Inches(0.55),
                  font_size=24, bold=True, color_hex=GOLD, align=PP_ALIGN.CENTER)
    _add_text_box(slide, label, left + Inches(0.05), top + Inches(0.6), width - Inches(0.1), Inches(0.35),
                  font_size=9, bold=False, color_hex=WHITE, align=PP_ALIGN.CENTER)


# ---------------------------------------------------------------------------
# Slide builders
# ---------------------------------------------------------------------------

def _slide1_executive_summary(prs: Presentation, overall: pd.Series) -> None:
    slide = _blank_slide(prs)
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, SLIDE_H, WHITE)
    _slide_header(slide, "Executive Summary",
                  "E15 / Sporting Kansas City  |  In-Seat Mobile Delivery Case Study")

    # KPI strip
    kpi_data = [
        ("Total Orders", "760"),
        ("Mean Delivery", f"{overall['mean_min']:.1f} min"),
        ("Median Delivery", f"{overall['median_min']:.1f} min"),
        ("Within 15 min", f"{overall['pct_within_15'] * 100:.1f}%"),
    ]
    strip_left = Inches(0.35)
    for i, (lbl, val) in enumerate(kpi_data):
        _kpi_box(slide, lbl, val, strip_left + Inches(i * 3.2), Inches(1.3))

    # Finding bullets
    bullets = [
        (f"Service was acceptable for the typical guest but inconsistent at the tail: "
         f"median delivery was {overall['median_min']:.0f} minutes, "
         f"yet ~10% of orders exceeded {overall['p90_min']:.0f} minutes."),
        ("The largest breakdown was concentrated in one territory during peak demand, "
         "most consistent with a coverage and routing gap rather than a venue-wide vendor issue."),
        ("Next event, priority operational test: rebalance Dave-area coverage during the "
         "12:45 PM-2:30 PM surge window and monitor order aging live."),
    ]
    bullet_icons = [" 1.", " 2.", " 3."]
    colors = [STEEL, NAVY, GOLD]
    top_start = Inches(2.55)
    for i, (icon, bullet) in enumerate(zip(bullet_icons, bullets)):
        _add_rect(slide, Inches(0.35), top_start + Inches(i * 1.45), Inches(0.35), Inches(1.2), colors[i])
        _add_text_box(slide, icon, Inches(0.35), top_start + Inches(i * 1.45) + Inches(0.3),
                      Inches(0.35), Inches(0.6), font_size=13, bold=True, color_hex=WHITE, align=PP_ALIGN.CENTER)
        _add_text_box(slide, bullet, Inches(0.82), top_start + Inches(i * 1.45) + Inches(0.1),
                      Inches(12.1), Inches(1.1), font_size=12, bold=False, color_hex=DARK_TEXT)

    # Footer
    _add_text_box(slide, "Sporting Kansas City  |  E15 Analytics  |  Confidential",
                  Inches(0), Inches(7.2), SLIDE_W, Inches(0.3),
                  font_size=8, color_hex=MID_GRAY, align=PP_ALIGN.CENTER)


def _slide2_business_context(prs: Presentation) -> None:
    slide = _blank_slide(prs)
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, SLIDE_H, WHITE)
    _slide_header(slide, "Business Context & Data Scope",
                  "What the data covers and how delivery time is defined")

    # Process flow boxes
    steps = [
        ("Fan places\nmobile order", NAVY),
        ("Vendor\nnotified", STEEL),
        ("Vendor claims\n& prepares", STEEL),
        ("Vendor walks\nto section", STEEL),
        ("Order\ndelivered", NAVY),
    ]
    box_w = Inches(2.1)
    box_h = Inches(0.85)
    flow_top = Inches(1.35)
    gap = Inches(0.2)
    arrow_y = flow_top + box_h / 2

    total_w = len(steps) * float(box_w) + (len(steps) - 1) * float(gap)
    flow_left = (float(SLIDE_W) - total_w) / 2

    for i, (label, color) in enumerate(steps):
        left = flow_left + i * (float(box_w) + float(gap))
        _add_rect(slide, Emu(int(left)), flow_top, box_w, box_h, color)
        _add_text_box(slide, label, Emu(int(left)) + Inches(0.05), flow_top + Inches(0.05),
                      box_w - Inches(0.1), box_h - Inches(0.1),
                      font_size=10, bold=True, color_hex=WHITE, align=PP_ALIGN.CENTER)
        if i < len(steps) - 1:
            arrow_left = Emu(int(left)) + box_w
            _add_text_box(slide, "-->", arrow_left, arrow_y - Inches(0.2), gap, Inches(0.4),
                          font_size=12, bold=True, color_hex=MID_GRAY, align=PP_ALIGN.CENTER)

    # Brace annotation: what we measure
    _add_rect(slide, Emu(int(flow_left)), Inches(2.3), Emu(int(total_w)), Inches(0.06), AMBER)
    _add_text_box(slide, "Cycle time measured: Order Submitted --> Order Delivered",
                  Emu(int(flow_left)), Inches(2.4), Emu(int(total_w)), Inches(0.4),
                  font_size=10, bold=True, color_hex=AMBER, align=PP_ALIGN.CENTER)
    _add_text_box(slide,
                  "Note: Internal breakdown (claim delay, prep time, transit time) is NOT captured "
                  "in this dataset. All recommendations are based on end-to-end cycle time only.",
                  Emu(int(flow_left)), Inches(2.85), Emu(int(total_w)), Inches(0.5),
                  font_size=9, color_hex=DARK_TEXT, italic=True, align=PP_ALIGN.CENTER)

    # Data scope box (left)
    _add_rect(slide, Inches(0.4), Inches(3.5), Inches(4.5), Inches(3.6), LIGHT_GRAY)
    scope_items = [
        "Dataset: 760 orders, single event",
        "Vendors: 6 (Abe, Bob, Cathy, Dave, Eli, Frank)",
        "Sections: 88 unique seats (4 - 232)",
        "Order window: 12:48 PM - 4:11 PM",
        "Event start: 1:20 PM",
        "Item count range: 1 - 11 per order",
        "Avg items per order: 2.9",
        "Data quality: No nulls, no duplicates",
    ]
    _add_text_box(slide, "Data Scope", Inches(0.55), Inches(3.55), Inches(4.2), Inches(0.4),
                  font_size=12, bold=True, color_hex=NAVY)
    for j, item in enumerate(scope_items):
        _add_text_box(slide, f"  {item}", Inches(0.55), Inches(4.0) + Inches(j * 0.37),
                      Inches(4.2), Inches(0.35), font_size=9.5, color_hex=DARK_TEXT)

    # KPI glossary (right)
    _add_rect(slide, Inches(5.3), Inches(3.5), Inches(7.6), Inches(3.6), LIGHT_GRAY)
    _add_text_box(slide, "KPI Definitions", Inches(5.5), Inches(3.55), Inches(7.2), Inches(0.4),
                  font_size=12, bold=True, color_hex=NAVY)
    gloss = [
        ("Mean", "Average delivery time. Headline figure — sensitive to outliers."),
        ("Median", "Middle delivery time. Best indicator of the typical guest experience."),
        ("P90", "90th percentile. The time within which 90% of orders were delivered. "
                "Captures tail risk that the mean obscures."),
        ("Within-X-min", "Share of orders delivered within 10, 15, or 20 minutes. "
                          "Converts time data into actionable service-level language."),
    ]
    for j, (term, defn) in enumerate(gloss):
        top = Inches(4.0) + Inches(j * 0.75)
        _add_text_box(slide, term, Inches(5.5), top, Inches(1.3), Inches(0.35),
                      font_size=10, bold=True, color_hex=STEEL)
        _add_text_box(slide, defn, Inches(6.85), top, Inches(5.8), Inches(0.65),
                      font_size=9, color_hex=DARK_TEXT)

    _add_text_box(slide, "Sporting Kansas City  |  E15 Analytics  |  Confidential",
                  Inches(0), Inches(7.2), SLIDE_W, Inches(0.3),
                  font_size=8, color_hex=MID_GRAY, align=PP_ALIGN.CENTER)


def _slide3_demand_over_time(prs: Presentation, fig_path: Path, kpi_phase: pd.DataFrame) -> None:
    slide = _blank_slide(prs)
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, SLIDE_H, WHITE)
    _slide_header(slide, "When Did Service Break Down?",
                  "Order volume and delivery time by 15-minute window — surge pressure peaks from 12:45 PM to 2:30 PM")

    _add_image(slide, fig_path, Inches(0.3), Inches(1.25), Inches(9.0), Inches(4.5))

    # Phase summary table (right panel)
    _add_rect(slide, Inches(9.55), Inches(1.25), Inches(3.5), Inches(4.5), LIGHT_GRAY)
    _add_text_box(slide, "By Game Phase", Inches(9.65), Inches(1.3), Inches(3.3), Inches(0.38),
                  font_size=11, bold=True, color_hex=NAVY)
    headers = ["Phase", "Orders", "Median"]
    col_lefts = [Inches(9.65), Inches(11.1), Inches(12.05)]
    col_widths = [Inches(1.4), Inches(0.9), Inches(0.9)]
    for ci, hdr in enumerate(headers):
        _add_text_box(slide, hdr, col_lefts[ci], Inches(1.72), col_widths[ci], Inches(0.3),
                      font_size=9, bold=True, color_hex=STEEL)
    for ri, row in enumerate(kpi_phase.itertuples()):
        row_top = Inches(2.08) + Inches(ri * 0.55)
        bg = LIGHT_GRAY if ri % 2 == 0 else WHITE
        _add_rect(slide, Inches(9.58), row_top - Inches(0.04), Inches(3.42), Inches(0.52), bg)
        vals = [str(row.game_phase), str(int(row.order_count)), f"{row.median_min:.1f} min"]
        for ci, val in enumerate(vals):
            _add_text_box(slide, val, col_lefts[ci], row_top, col_widths[ci], Inches(0.45),
                          font_size=9, color_hex=DARK_TEXT)

    # Key finding
    _add_rect(slide, Inches(0.3), Inches(5.95), Inches(12.75), Inches(0.85), LIGHT_GRAY)
    _add_text_box(slide,
                  "Key finding: Order volume peaks from pre-event through the first 60 minutes of game play "
                  "(approx. 12:45 PM-2:30 PM); median delivery time tracks closely with demand load, "
                  "indicating a capacity-constrained system during this surge window.",
                  Inches(0.45), Inches(6.0), Inches(12.5), Inches(0.75),
                  font_size=10, color_hex=DARK_TEXT)

    _add_text_box(slide, "Sporting Kansas City  |  E15 Analytics  |  Confidential",
                  Inches(0), Inches(7.2), SLIDE_W, Inches(0.3),
                  font_size=8, color_hex=MID_GRAY, align=PP_ALIGN.CENTER)


def _slide4_service_level(prs: Presentation, fig_path: Path, overall: pd.Series) -> None:
    slide = _blank_slide(prs)
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, SLIDE_H, WHITE)
    _slide_header(slide, "Overall Service Level",
                  "Mean hides the tail — median and P90 tell the full story")

    # KPI strip
    kpi_data = [
        ("Mean", f"{overall['mean_min']:.1f} min"),
        ("Median", f"{overall['median_min']:.1f} min"),
        ("P90", f"{overall['p90_min']:.1f} min"),
        ("Max", f"{overall['max_min']:.0f} min"),
    ]
    for i, (lbl, val) in enumerate(kpi_data):
        _kpi_box(slide, lbl, val, Inches(0.35 + i * 3.22), Inches(1.3), Inches(3.0), Inches(0.95))

    _add_image(slide, fig_path, Inches(0.3), Inches(2.45), Inches(12.75), Inches(4.1))

    _add_rect(slide, Inches(0.3), Inches(6.6), Inches(12.75), Inches(0.55), LIGHT_GRAY)
    tail_orders = int(overall.get("orders_exceeding_p90", round(overall["total_orders"] * 0.10)))
    _add_text_box(slide,
                  f"Key finding: Median of {overall['median_min']:.0f} min is encouraging for a launch "
                  f"environment, but the P90 of {overall['p90_min']:.0f} min means ~{tail_orders} orders "
                  f"experienced delays exceeding 30 minutes. The operational problem is not the average order; "
                  "it is the unstable tail during the surge window, where complaints and recovery effort concentrate.",
                  Inches(0.45), Inches(6.63), Inches(12.45), Inches(0.5),
                  font_size=10, color_hex=DARK_TEXT)

    _add_text_box(slide, "Sporting Kansas City  |  E15 Analytics  |  Confidential",
                  Inches(0), Inches(7.2), SLIDE_W, Inches(0.3),
                  font_size=8, color_hex=MID_GRAY, align=PP_ALIGN.CENTER)


def _slide5_vendor_performance(prs: Presentation, fig_path: Path, kpi_vendor: pd.DataFrame) -> None:
    slide = _blank_slide(prs)
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, SLIDE_H, WHITE)
    _slide_header(slide, "Where Was the Burden Concentrated?",
                  "Performance gaps are mostly territory-based — Dave's zone shows the clearest routing or coverage pressure")

    _add_image(slide, fig_path, Inches(0.3), Inches(1.25), Inches(8.5), Inches(4.75))

    # Vendor summary table (right panel)
    _add_rect(slide, Inches(9.0), Inches(1.25), Inches(4.0), Inches(5.3), LIGHT_GRAY)
    _add_text_box(slide, "Vendor Detail", Inches(9.1), Inches(1.3), Inches(3.8), Inches(0.38),
                  font_size=11, bold=True, color_hex=NAVY)
    headers = ["Vendor", "Orders", "Mean", "P90", "<=15%"]
    col_lefts = [Inches(9.1), Inches(9.75), Inches(10.45), Inches(11.2), Inches(11.9)]
    col_widths = [Inches(0.62), Inches(0.65), Inches(0.7), Inches(0.65), Inches(0.9)]
    for ci, hdr in enumerate(headers):
        _add_text_box(slide, hdr, col_lefts[ci], Inches(1.72), col_widths[ci], Inches(0.3),
                      font_size=8.5, bold=True, color_hex=STEEL)
    kv_sorted = kpi_vendor.sort_values("p90_min")
    for ri, row in enumerate(kv_sorted.itertuples()):
        row_top = Inches(2.07) + Inches(ri * 0.72)
        highlight = row.Vendor == "Dave"
        bg = "#FFF3E0" if highlight else (LIGHT_GRAY if ri % 2 == 0 else WHITE)
        _add_rect(slide, Inches(9.02), row_top - Inches(0.04), Inches(3.95), Inches(0.68), bg)
        vals = [
            row.Vendor,
            str(int(row.order_count)),
            f"{row.mean_min:.1f}",
            f"{row.p90_min:.0f}",
            f"{row.pct_within_15 * 100:.0f}%",
        ]
        for ci, val in enumerate(vals):
            bold_v = highlight and ci == 0
            _add_text_box(slide, val, col_lefts[ci], row_top, col_widths[ci], Inches(0.6),
                          font_size=9, bold=bold_v, color_hex=NAVY if highlight else DARK_TEXT)

    # Finding + context
    _add_rect(slide, Inches(0.3), Inches(6.1), Inches(8.45), Inches(0.75), LIGHT_GRAY)
    _add_text_box(slide,
                  "Key finding: Dave's territory shows P90 delivery of ~46 min vs. system P90 of ~29 min. "
                  "Vendor coverage is mostly territory-based with limited section overlap, so this gap is most "
                  "consistent with a routing or coverage burden in Dave's zone rather than vendor skill. "
                  "See Appendix for section-level detail.",
                  Inches(0.45), Inches(6.13), Inches(8.2), Inches(0.7),
                  font_size=9.5, color_hex=DARK_TEXT)

    _add_text_box(slide, "Sporting Kansas City  |  E15 Analytics  |  Confidential",
                  Inches(0), Inches(7.2), SLIDE_W, Inches(0.3),
                  font_size=8, color_hex=MID_GRAY, align=PP_ALIGN.CENTER)


def _slide6_item_complexity(prs: Presentation, fig_path: Path, kpi_item: pd.DataFrame) -> None:
    slide = _blank_slide(prs)
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, SLIDE_H, WHITE)
    _slide_header(slide, "Order Complexity & Delivery Time",
                  "Measurable but secondary effect: complexity compounds surge pressure, not a standalone root cause")

    _add_image(slide, fig_path, Inches(0.3), Inches(1.25), Inches(8.5), Inches(4.9))

    # Item bucket table
    _add_rect(slide, Inches(9.0), Inches(1.25), Inches(4.0), Inches(4.0), LIGHT_GRAY)
    _add_text_box(slide, "Item Bucket Detail", Inches(9.1), Inches(1.3), Inches(3.8), Inches(0.38),
                  font_size=11, bold=True, color_hex=NAVY)
    hdrs = ["Bucket", "Orders", "Mean", "P90", "<=15%"]
    col_lefts2 = [Inches(9.1), Inches(9.8), Inches(10.55), Inches(11.25), Inches(12.0)]
    col_widths2 = [Inches(0.65), Inches(0.7), Inches(0.65), Inches(0.65), Inches(0.7)]
    for ci, hdr in enumerate(hdrs):
        _add_text_box(slide, hdr, col_lefts2[ci], Inches(1.72), col_widths2[ci], Inches(0.3),
                      font_size=8.5, bold=True, color_hex=STEEL)
    for ri, row in enumerate(kpi_item.itertuples()):
        row_top = Inches(2.07) + Inches(ri * 0.88)
        bg = LIGHT_GRAY if ri % 2 == 0 else WHITE
        _add_rect(slide, Inches(9.02), row_top - Inches(0.04), Inches(3.95), Inches(0.84), bg)
        vals = [
            str(row.item_bucket),
            str(int(row.order_count)),
            f"{row.mean_min:.1f} min",
            f"{row.p90_min:.0f} min",
            f"{row.pct_within_15 * 100:.0f}%",
        ]
        for ci, val in enumerate(vals):
            _add_text_box(slide, val, col_lefts2[ci], row_top + Inches(0.15),
                          col_widths2[ci], Inches(0.6),
                          font_size=9, color_hex=DARK_TEXT)

    _add_rect(slide, Inches(0.3), Inches(6.25), Inches(12.75), Inches(0.68), LIGHT_GRAY)
    small_p90 = float(kpi_item.loc[kpi_item["item_bucket"] == "1-2 items", "p90_min"].values[0])
    large_p90 = float(kpi_item.loc[kpi_item["item_bucket"] == "5+ items", "p90_min"].values[0])
    small_mean = float(kpi_item.loc[kpi_item["item_bucket"] == "1-2 items", "mean_min"].values[0])
    large_mean = float(kpi_item.loc[kpi_item["item_bucket"] == "5+ items", "mean_min"].values[0])
    _add_text_box(slide,
                  f"Key finding: Order size has a measurable but secondary effect. 5+ item orders average "
                  f"{large_mean:.1f} minutes vs. {small_mean:.1f} minutes for 1-2 item orders, with a modest "
                  f"P90 widening from {small_p90:.0f} to {large_p90:.0f} minutes. I would frame complexity as "
                  "a surge multiplier that compounds delays during peak windows, not as the primary root cause.",
                  Inches(0.45), Inches(6.28), Inches(12.45), Inches(0.62),
                  font_size=10, color_hex=DARK_TEXT)

    _add_text_box(slide, "Sporting Kansas City  |  E15 Analytics  |  Confidential",
                  Inches(0), Inches(7.2), SLIDE_W, Inches(0.3),
                  font_size=8, color_hex=MID_GRAY, align=PP_ALIGN.CENTER)


def _slide7_recommendations(prs: Presentation) -> None:
    slide = _blank_slide(prs)
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, SLIDE_H, WHITE)
    _slide_header(slide, "Recommendations",
                  "Three horizons: next event, near-term process, long-term analytics")

    tiers = [
        {
            "title": "Immediate  |  Next Event",
            "color": NAVY,
            "items": [
                "Rebalance Dave's territory or assign a second vendor to highest-demand sections. Evaluate success using within-15-minute rate, P90, and count of orders aging past 15 minutes during the 12:45 PM-2:30 PM surge.",
                "Add surge staffing coverage in the 12:45 PM-2:30 PM window (peak volume + highest median delay).",
                "During the 12:45 PM-2:30 PM surge window, monitor backlog separately for larger orders and consider dedicated handling only if queue aging rises.",
                "Set a live order-aging alert at 15 minutes so operations can intervene before a guest complaint.",
            ],
        },
        {
            "title": "Near-Term  |  2-6 Weeks",
            "color": STEEL,
            "items": [
                "Use 80% within 15 minutes and P90 < 25 minutes as pilot operating targets over the next several events, then refine once multi-event data is available.",
                "Redesign territory assignments using walking distance + historical demand weighting per section.",
                "Build an automated post-event recap dashboard (zone-level KPIs, long-delay flags, trend lines).",
                "Create escalation playbook: what operations does when a zone exceeds the live alert threshold.",
            ],
        },
        {
            "title": "Long-Term  |  Analytics Roadmap",
            "color": GOLD,
            "items": [
                "Capture granular timestamps (order claimed, prep complete, vendor dispatched) to isolate root cause.",
                "Build demand forecast by game phase x section cluster, integrating ticket sales and event type.",
                "Implement vendor workload balancing: dynamic zone reallocation when a territory exceeds backlog.",
                "Deploy guest-facing ETA and satisfaction signal to close the feedback loop on service quality.",
            ],
        },
    ]

    col_w = Inches(4.2)
    col_top = Inches(1.25)
    col_h = Inches(5.9)
    gap = Inches(0.16)
    start_left = Inches(0.3)

    for i, tier in enumerate(tiers):
        left = start_left + Inches(i * (float(col_w) + float(gap)) / Inches(1))
        _add_rect(slide, left, col_top, col_w, col_h, LIGHT_GRAY)
        # Header bar
        _add_rect(slide, left, col_top, col_w, Inches(0.52), tier["color"])
        _add_text_box(slide, tier["title"], left + Inches(0.1), col_top + Inches(0.06),
                      col_w - Inches(0.2), Inches(0.42),
                      font_size=10.5, bold=True, color_hex=WHITE)
        for j, item in enumerate(tier["items"]):
            item_top = col_top + Inches(0.62) + Inches(j * 1.3)
            _add_rect(slide, left + Inches(0.1), item_top, Inches(0.06), Inches(1.1), tier["color"])
            _add_text_box(slide, item, left + Inches(0.25), item_top, col_w - Inches(0.35), Inches(1.2),
                          font_size=9.5, color_hex=DARK_TEXT)

    _add_text_box(slide, "Sporting Kansas City  |  E15 Analytics  |  Confidential",
                  Inches(0), Inches(7.2), SLIDE_W, Inches(0.3),
                  font_size=8, color_hex=MID_GRAY, align=PP_ALIGN.CENTER)


def _slide8_missing_data(prs: Presentation) -> None:
    slide = _blank_slide(prs)
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, SLIDE_H, WHITE)
    _slide_header(slide, "Missing Data & Next Steps",
                  "What this dataset reveals, what it cannot, and what to request")

    # Left: what we can and cannot see
    _add_rect(slide, Inches(0.3), Inches(1.3), Inches(4.8), Inches(5.7), LIGHT_GRAY)
    _add_text_box(slide, "What This Dataset Reveals", Inches(0.45), Inches(1.35), Inches(4.5), Inches(0.38),
                  font_size=11, bold=True, color_hex=NAVY)
    can_see = [
        "End-to-end cycle time (submitted to delivered)",
        "Demand distribution across 15-min windows",
        "Territory-level performance gaps (vendor as zone proxy)",
        "Order complexity effect on delivery time",
        "Tail risk: which orders and windows drive the P90",
    ]
    for j, item in enumerate(can_see):
        _add_text_box(slide, f"  + {item}", Inches(0.45), Inches(1.82) + Inches(j * 0.5),
                      Inches(4.5), Inches(0.48), font_size=9.5, color_hex=STEEL)

    _add_text_box(slide, "What It Cannot Isolate", Inches(0.45), Inches(4.37), Inches(4.5), Inches(0.38),
                  font_size=11, bold=True, color_hex=NAVY)
    cannot_see = [
        "Where in the cycle time is lost (claim? prep? transit?)",
        "Whether delays are driven by distance or demand density",
        "App/system issues vs. operational issues",
        "Guest satisfaction impact of delayed orders",
    ]
    for j, item in enumerate(cannot_see):
        _add_text_box(slide, f"  - {item}", Inches(0.45), Inches(4.85) + Inches(j * 0.5),
                      Inches(4.5), Inches(0.48), font_size=9.5, color_hex=DARK_TEXT)

    # Right: data to request
    _add_rect(slide, Inches(5.4), Inches(1.3), Inches(7.6), Inches(5.7), LIGHT_GRAY)
    _add_text_box(slide, "Additional Data to Request", Inches(5.55), Inches(1.35), Inches(7.3), Inches(0.38),
                  font_size=11, bold=True, color_hex=NAVY)
    requests = [
        ("order_claimed_at", "Vendor pickup timestamp — isolates claim delay from prep+transit"),
        ("order_ready_at", "Prep complete timestamp — separates kitchen time from walking time"),
        ("vendor_start_location", "Base point for each vendor — enables routing distance calc"),
        ("promised_eta_to_guest", "App-shown ETA vs. actual — quantifies expectation gap"),
        ("cancellation_refund_flag", "Were any orders cancelled? Should be excluded from KPI"),
        ("staffing_schedule", "Shift assignments by vendor and time — links delays to coverage gaps"),
        ("product_mix", "What was ordered — identifies high-complexity SKUs that slow prep"),
        ("guest_satisfaction_signal", "App rating or complaint flag — closes the feedback loop"),
        ("multi_order_carry_flag", "Were multiple orders carried per trip? Changes routing math entirely"),
    ]
    for j, (field, desc) in enumerate(requests):
        top = Inches(1.82) + Inches(j * 0.57)
        _add_text_box(slide, field, Inches(5.55), top, Inches(2.2), Inches(0.5),
                      font_size=9, bold=True, color_hex=STEEL)
        _add_text_box(slide, desc, Inches(7.8), top, Inches(5.0), Inches(0.5),
                      font_size=9, color_hex=DARK_TEXT)

    # Closing statement
    _add_rect(slide, Inches(0.3), Inches(7.05), Inches(12.75), Inches(0.1), AMBER)
    closing = (
        "This dataset is sufficient to identify service-level pressure points and likely routing/capacity issues, "
        "but not enough to isolate where the cycle breaks internally. Near-term: manage peak demand and territory "
        "balance more actively. Longer-term: upgrade timestamp capture to separate claim, prep, transit, and handoff."
    )
    _add_text_box(slide, closing, Inches(0.45), Inches(6.6), Inches(12.45), Inches(0.75),
                  font_size=9.5, italic=True, color_hex=DARK_TEXT)

    _add_text_box(slide, "Sporting Kansas City  |  E15 Analytics  |  Confidential",
                  Inches(0), Inches(7.2), SLIDE_W, Inches(0.3),
                  font_size=8, color_hex=MID_GRAY, align=PP_ALIGN.CENTER)


def _slide9_section_hotspots(prs: Presentation, kpi_section: pd.DataFrame, kpi_vendor: pd.DataFrame) -> None:
    """Appendix: section-level proof point for the Dave territory claim."""
    slide = _blank_slide(prs)
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, SLIDE_H, WHITE)
    _slide_header(slide, "Appendix: Section-Level Hotspot Detail",
                  "Slowest sections by median delivery time — validates territory hypothesis")

    # Split into Dave vs all others
    dave_sections = kpi_section[kpi_section["primary_vendor"] == "Dave"].sort_values(
        "median_min", ascending=False
    ).head(10)
    other_sections = kpi_section[kpi_section["primary_vendor"] != "Dave"].sort_values(
        "median_min", ascending=False
    ).head(10)

    def _section_table(slide, title: str, df: pd.DataFrame, left: float, top: float,
                       width: float, highlight_color: str) -> None:
        table_w = Inches(width)
        _add_rect(slide, Inches(left), Inches(top), table_w, Inches(0.42), highlight_color)
        _add_text_box(slide, title, Inches(left + 0.1), Inches(top + 0.04), table_w - Inches(0.2), Inches(0.35),
                      font_size=10.5, bold=True, color_hex=WHITE)
        hdrs = ["Section", "Vendor", "Orders", "Median", "Mean"]
        col_offsets = [0.12, 0.9, 1.7, 2.45, 3.2]
        col_widths_t = [0.75, 0.75, 0.72, 0.72, 0.72]
        hdr_top = Inches(top + 0.48)
        for ci, hdr in enumerate(hdrs):
            _add_text_box(slide, hdr, Inches(left + col_offsets[ci]), hdr_top,
                          Inches(col_widths_t[ci]), Inches(0.3),
                          font_size=8.5, bold=True, color_hex=STEEL)
        for ri, row in enumerate(df.itertuples()):
            row_top_i = Inches(top + 0.82) + Inches(ri * 0.52)
            bg = LIGHT_GRAY if ri % 2 == 0 else WHITE
            _add_rect(slide, Inches(left + 0.05), row_top_i - Inches(0.03), table_w - Inches(0.1), Inches(0.49), bg)
            vals = [
                str(int(row.Section)),
                str(row.primary_vendor),
                str(int(row.order_count)),
                f"{row.median_min:.1f} min",
                f"{row.mean_min:.1f} min",
            ]
            for ci, val in enumerate(vals):
                _add_text_box(slide, val, Inches(left + col_offsets[ci]), row_top_i,
                              Inches(col_widths_t[ci]), Inches(0.45),
                              font_size=9, color_hex=DARK_TEXT)

    _section_table(slide, "Slowest Sections — Dave's Territory", dave_sections,
                   left=0.3, top=1.25, width=4.2, highlight_color=NAVY)
    _section_table(slide, "Slowest Sections — All Other Vendors", other_sections,
                   left=4.75, top=1.25, width=4.2, highlight_color=STEEL)

    # Context note
    _add_rect(slide, Inches(9.2), Inches(1.25), Inches(3.85), Inches(5.7), LIGHT_GRAY)
    _add_text_box(slide, "How to Read This", Inches(9.3), Inches(1.3), Inches(3.65), Inches(0.38),
                  font_size=11, bold=True, color_hex=NAVY)
    notes = [
        "Sections with fewer than 5 orders are excluded to avoid small-sample noise.",
        "Dave's territory contains the densest concentration of persistently slow sections, "
        "while a few isolated slow sections also appear in other territories.",
        "This is more consistent with a territory-specific burden than a venue-wide issue, "
        "but it is not exclusive to Dave's zone.",
        "Next step: overlay vendor start locations or walking distance estimates to "
        "confirm the routing hypothesis before redesigning territories.",
    ]
    for j, note in enumerate(notes):
        _add_text_box(slide, f"  {note}", Inches(9.3), Inches(1.82) + Inches(j * 0.95),
                      Inches(3.65), Inches(0.9), font_size=9.5, color_hex=DARK_TEXT)

    _add_text_box(slide, "APPENDIX  |  Sporting Kansas City  |  E15 Analytics  |  Confidential",
                  Inches(0), Inches(7.2), SLIDE_W, Inches(0.3),
                  font_size=8, color_hex=MID_GRAY, align=PP_ALIGN.CENTER)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run() -> Path:
    ensure_project_directories()

    # Load data
    silver = load_parquet(SILVER_DIR, "delivery_silver")
    kpi_overall_df = load_parquet(GOLD_DIR, "kpi_overall")
    kpi_trend = load_parquet(GOLD_DIR, "kpi_time_trend")
    kpi_vendor = load_parquet(GOLD_DIR, "kpi_vendor")
    kpi_item = load_parquet(GOLD_DIR, "kpi_item_bucket")
    kpi_phase = load_parquet(GOLD_DIR, "kpi_game_phase")
    kpi_section = load_parquet(GOLD_DIR, "kpi_section")

    overall = kpi_overall_df.iloc[0]

    # Restore categorical ordering for game_phase
    from e15.contracts.delivery_contract import GAME_PHASE_LABELS
    kpi_phase["game_phase"] = pd.Categorical(kpi_phase["game_phase"], categories=GAME_PHASE_LABELS, ordered=True)
    kpi_phase = kpi_phase.sort_values("game_phase")

    # Generate charts
    print("Generating charts...")
    fig_trend = _chart_demand_over_time(kpi_trend, FIGURES_DIR)
    print(f"  Saved {fig_trend.name}")
    fig_svc = _chart_service_level(overall, silver, FIGURES_DIR)
    print(f"  Saved {fig_svc.name}")
    fig_vendor = _chart_vendor_performance(kpi_vendor, FIGURES_DIR)
    print(f"  Saved {fig_vendor.name}")
    fig_item = _chart_item_complexity(kpi_item, FIGURES_DIR)
    print(f"  Saved {fig_item.name}")
    _chart_game_phase(kpi_phase, FIGURES_DIR)

    # Build deck
    print("Building presentation...")
    prs = _new_presentation()

    _slide1_executive_summary(prs, overall)
    print("  Slide 1: Executive Summary")
    _slide4_service_level(prs, fig_svc, overall)
    print("  Slide 2: Overall Service Level")
    _slide2_business_context(prs)
    print("  Slide 3: Business Context & Data Scope")
    _slide3_demand_over_time(prs, fig_trend, kpi_phase)
    print("  Slide 4: When Did Service Break Down?")
    _slide5_vendor_performance(prs, fig_vendor, kpi_vendor)
    print("  Slide 5: Vendor Performance")
    _slide6_item_complexity(prs, fig_item, kpi_item)
    print("  Slide 6: Item Complexity")
    _slide7_recommendations(prs)
    print("  Slide 7: Recommendations")
    _slide8_missing_data(prs)
    print("  Slide 8: Missing Data")
    _slide9_section_hotspots(prs, kpi_section, kpi_vendor)
    print("  Slide 9: Appendix — Section Hotspots")

    output_path = REPORTS_DIR / "E15_Mobile_Delivery_Analysis.pptx"
    prs.save(str(output_path))
    print(f"\nDeck saved -> {output_path}")
    print("Export to PDF: File -> Save As -> PDF in PowerPoint, or use LibreOffice.")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build E15 delivery analysis slide deck.")
    parser.parse_args()
    run()


if __name__ == "__main__":
    main()
