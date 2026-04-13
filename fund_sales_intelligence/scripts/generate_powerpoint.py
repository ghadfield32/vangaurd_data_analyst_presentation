"""
Generate professional PowerPoint presentation with KPI-first structure.
Final revision: 14 main slides + appendix, tightened narrative for 15-20 min delivery.

Outputs:
- outputs/reports/presentation.pptx (professional KPI-first deck)
"""

import sys
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor

PIPELINE_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PIPELINE_ROOT / "data"
GOLD_DIR = DATA_DIR / "gold"
OUTPUTS_DIR = PIPELINE_ROOT / "outputs"
FIGURES_DIR = OUTPUTS_DIR / "figures"
REPORTS_DIR = OUTPUTS_DIR / "reports"

# === COLORS (Vanguard brand) ===
VANGUARD_NAVY = RGBColor(0, 51, 102)  # #003366
VANGUARD_RED = RGBColor(204, 102, 0)  # #CC6600
WHITE = RGBColor(255, 255, 255)
LIGHT_GRAY = RGBColor(240, 240, 240)
DARK_GRAY = RGBColor(80, 80, 80)
GREEN = RGBColor(76, 175, 80)
ORANGE = RGBColor(255, 152, 0)


def load_golds():
    """Load all gold parquets."""
    return {
        "channel": pd.read_parquet(GOLD_DIR / "channel_comparison.parquet"),
        "territory": pd.read_parquet(GOLD_DIR / "territory_performance.parquet"),
        "broker": pd.read_parquet(GOLD_DIR / "broker_performance.parquet"),
        "category": pd.read_parquet(GOLD_DIR / "category_performance.parquet"),
        "geo": pd.read_parquet(GOLD_DIR / "geographic_performance.parquet"),
        "opportunity_gaps": pd.read_parquet(GOLD_DIR / "opportunity_gaps.parquet"),
        "broker_category": pd.read_parquet(
            GOLD_DIR / "broker_category_performance.parquet"
        ),
        "territory_category": pd.read_parquet(
            GOLD_DIR / "territory_category_performance.parquet"
        ),
        "channel_category": pd.read_parquet(
            GOLD_DIR / "channel_category_performance.parquet"
        ),
    }


def add_title_slide(prs, title, subtitle):
    """Add a title slide."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = VANGUARD_NAVY

    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(2), Inches(9), Inches(1.5))
    title_frame = title_box.text_frame
    title_frame.word_wrap = True
    p = title_frame.paragraphs[0]
    p.text = title
    p.font.size = Pt(54)
    p.font.bold = True
    p.font.color.rgb = WHITE

    subtitle_box = slide.shapes.add_textbox(Inches(0.5), Inches(3.8), Inches(9), Inches(2))
    subtitle_frame = subtitle_box.text_frame
    subtitle_frame.word_wrap = True
    for line in subtitle.split("\n"):
        if line:
            p = subtitle_frame.add_paragraph() if subtitle_frame.paragraphs[0].text else subtitle_frame.paragraphs[0]
            p.text = line
            p.font.size = Pt(20)
            p.font.color.rgb = VANGUARD_RED
            p.level = 0

    return slide


def add_content_slide(prs, title, content_list=None, figure_path=None, two_column=False):
    """Add a content slide."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = WHITE

    # Title bar
    title_shape = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(10), Inches(0.75))
    title_shape.fill.solid()
    title_shape.fill.fore_color.rgb = VANGUARD_NAVY
    title_shape.line.color.rgb = VANGUARD_NAVY

    title_frame = title_shape.text_frame
    title_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = title_frame.paragraphs[0]
    p.text = title
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = WHITE

    # Content
    if content_list:
        if two_column and figure_path:
            text_box = slide.shapes.add_textbox(Inches(0.5), Inches(1), Inches(4.8), Inches(6.2))
        else:
            text_box = slide.shapes.add_textbox(Inches(0.5), Inches(1), Inches(9), Inches(6.2))

        text_frame = text_box.text_frame
        text_frame.word_wrap = True

        for i, item in enumerate(content_list):
            if i == 0:
                p = text_frame.paragraphs[0]
            else:
                p = text_frame.add_paragraph()
            p.text = item
            p.font.size = Pt(13)
            p.font.color.rgb = DARK_GRAY
            p.level = 0
            p.space_before = Pt(4)
            p.space_after = Pt(4)

        if two_column and figure_path:
            slide.shapes.add_picture(str(figure_path), Inches(5.5), Inches(1.2), width=Inches(4))
    elif figure_path:
        slide.shapes.add_picture(str(figure_path), Inches(0.5), Inches(1), width=Inches(9))

    return slide


def add_kpi_dashboard_slide(prs, golds):
    """Add KPI Dashboard slide."""
    overall_client = golds["channel"]["total_client"].sum()
    overall_opp = golds["channel"]["total_opportunity"].sum()
    overall_share = overall_client / overall_opp if overall_opp > 0 else 0
    overall_gap = overall_opp - overall_client

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = WHITE

    # Title
    title_shape = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(10), Inches(0.75))
    title_shape.fill.solid()
    title_shape.fill.fore_color.rgb = VANGUARD_NAVY
    title_shape.line.color.rgb = VANGUARD_NAVY
    title_frame = title_shape.text_frame
    title_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = title_frame.paragraphs[0]
    p.text = "KPI Dashboard — Single Quarter Sales Flow Analysis"
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = WHITE

    # KPI boxes
    metrics = [
        ("Total Market\nSales", f"${overall_opp/1e9:.1f}B", VANGUARD_NAVY),
        ("Firm X\nSales", f"${overall_client/1e9:.2f}B", VANGUARD_RED),
        ("Market\nShare", f"{overall_share*100:.2f}%", GREEN),
        ("Sales\nGap", f"${overall_gap/1e9:.1f}B", ORANGE),
        ("Brokers\n(Resolved)", str(len(golds["broker"])), VANGUARD_NAVY),
        ("Fund\nCategories", str(len(golds["category"])), VANGUARD_RED),
        ("Sales\nTerritories", str(len(golds["territory"])), GREEN),
        ("Geographic\nZIPs", f"{len(golds['geo']):,}", ORANGE),
    ]

    x_positions = [0.5, 2.5, 4.5, 6.5]
    y_positions = [1.2, 3.2]

    for idx, (label, value, color) in enumerate(metrics):
        row = idx // 4
        col = idx % 4
        left = Inches(x_positions[col])
        top = Inches(y_positions[row])

        box = slide.shapes.add_shape(1, left, top, Inches(1.8), Inches(1.2))
        box.fill.solid()
        box.fill.fore_color.rgb = color
        box.line.color.rgb = color

        text_frame = box.text_frame
        text_frame.vertical_anchor = MSO_ANCHOR.TOP
        text_frame.margin_top = Inches(0.05)
        text_frame.margin_left = Inches(0.1)
        text_frame.margin_right = Inches(0.1)
        p = text_frame.paragraphs[0]
        p.text = label
        p.font.size = Pt(9)
        p.font.bold = True
        p.font.color.rgb = WHITE

        p = text_frame.add_paragraph()
        p.text = value
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = WHITE
        p.space_before = Pt(2)

    # Additional KPIs
    additional_box = slide.shapes.add_textbox(Inches(0.5), Inches(5), Inches(9), Inches(2))
    text_frame = additional_box.text_frame
    text_frame.word_wrap = True

    additional = [
        "• Top 10 brokers: 72.7% of gap  |  • Categories with any share: 62.7% (32/51)",
        "• Territories <5% share: 81.7% (58/71)  |  • White-space targets: $585M (11 broker-territories)",
    ]

    for i, item in enumerate(additional):
        if i == 0:
            p = text_frame.paragraphs[0]
        else:
            p = text_frame.add_paragraph()
        p.text = item
        p.font.size = Pt(12)
        p.font.color.rgb = DARK_GRAY

    return slide


def generate_presentation(golds):
    """Generate complete PowerPoint presentation."""
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)

    # Slide 1: Title
    add_title_slide(
        prs,
        "Mutual Fund Sales Intelligence",
        "Firm X Market Penetration & Growth Opportunity Analysis\n"
        "Vanguard Financial Advisor Services | Single Quarter",
    )

    # Slide 2: KPI Dashboard
    add_kpi_dashboard_slide(prs, golds)

    # Slide 3: Top 5 Findings
    add_content_slide(
        prs,
        "Top 5 Findings",
        [
            "1. Muni Bonds likely product or distribution gap (0.54% share, $15.5B market). Both IBD (0.64%) and Wirehouse (0.41%) near-zero suggests structural issue requiring validation.",
            "2. Broker concentration extreme: Top 10 = 72.7% of gap. All top 5 brokers <5% share despite largest markets = high-opportunity, concentrated priority.",
            "3. Territory I50 (IBD) = lowest IBD share (2.02%) AND hosts 4 of 11 white-space targets. Geographic and coverage gaps likely interconnected.",
            "4. Wirehouse paradox: Overall -85 bps vs IBD, yet outperforms in Small Value (+1,589 bps), Mid-Cap Blend (+764 bps). Gap likely product-mix driven.",
            "5. Category breadth inverse to concentration: 32/51 categories (62.7%) have share, yet top 5 = 47% of gap. Few focus areas unlock disproportionate upside.",
        ],
    )

    # Slide 4: Priority Stack (consolidated)
    add_content_slide(
        prs,
        "Priority Stack: 5 Ranked Actions",
        [
            "P1 [WEEKS]: Activate 11 white-space targets ($585M aggregate). Zero-client broker-territories requiring validation. Barclays/I48 = $205M opportunity.",
            "P2 [MONTHS]: Assess Muni Bonds (product offering? distribution coverage?). If gap confirmed, product strategy & territory coverage roadmap needed.",
            "P3 [6-12 MO]: Account plans at top 5 brokers ($66.4B gap = 50% of total). All <5% share; 1pp gain = ~$689M sales uplift.",
            "P4 [WEEKS]: Foreign Large Growth assessment ($3.65B gap, 0.00% share both channels). Product presence/absence decision informs roadmap.",
            "P5 [DIAGNOSTIC]: Understand Wirehouse success in Small Value (+1,589 bps vs IBD). Identify replicable practices; validate channel/product fit hypothesis.",
        ],
    )

    # Slide 5: Data & Methodology
    add_content_slide(
        prs,
        "Data & Methodology",
        [
            "Dataset: 1,753,349 sales transactions from single quarter (Q-specific; multi-quarter trend unknown)",
            "Dimensions: 443 brokers, 51 fund categories, 71 sales territories, 14,954 geographic ZIPs",
            "Core KPIs: Market Share = sales / opportunity (null where opportunity=0); Gap = opportunity - sales",
            "Ranking: Data-derived (no hard-coded thresholds); white-space targets = p90 gap threshold AND zero sales",
            "Validation: Pipeline lossless (zero rows/dollars lost); negative flows retained (likely redemptions)",
            "Caveats: Single quarter (seasonality unknown), no advisor-level data, no transaction-type breakdown, no reason-for-absence data",
        ],
    )

    # Slide 6: Channel Performance
    add_content_slide(
        prs,
        "Channel Performance: IBD vs Wirehouse",
        [
            "IBD (46 territories): $83.7B market, $3.73B Firm X sales, 4.45% share, $79.9B gap",
            "Wirehouse (25 territories): $53.7B market, $1.93B Firm X sales, 3.60% share, $51.7B gap",
            "Overall gap: 85 bps (Wirehouse below). BUT: Wirehouse outperforms in 3 core categories:",
            "  • Small Value: Wirehouse 49.9% vs IBD 34.1% (+1,589 bps)",
            "  • Mid-Cap Blend: Wirehouse 26.2% vs IBD 18.6% (+764 bps)",
            "  • Multi Asset Alloc: Wirehouse 4.88% vs IBD 2.60% (+228 bps)",
            "Hypothesis: Channel gap driven by category mix (Firm X weighted to IBD-favoring products), not execution weakness.",
        ],
        FIGURES_DIR / "01_channel_share.png",
        two_column=True,
    )

    # Slide 7: Territory Prioritization
    add_content_slide(
        prs,
        "Territory Prioritization",
        [
            "Breadth: 81.7% of territories (58/71) below 5% share = near-universal underperformance",
            "Concentration: Top 5 gaps = W18 ($2.98B), W10 ($2.72B), I26 ($2.65B), W20 ($2.61B), W03 ($2.58B)",
            "Worst by share: W09 (1.76% share, $1.93B gap), I50 (2.02% share, $1.29B gap, IBD channel)",
            "I50 paradox: Lowest IBD share (2.02%) + 4 of 11 white-space targets. Suggests territory has both coverage and quality gaps.",
            "Channel difference: IBD avg 4.42% share vs Wirehouse avg 3.55% (+87 bps)",
        ],
        FIGURES_DIR / "04_territory_gap_top15.png",
        two_column=True,
    )

    # Slide 8: Broker Landscape
    add_content_slide(
        prs,
        "Broker Landscape: Concentration & Underserving",
        [
            "Top 10 brokers = 72.7% of gap ($95.7B). Top 5: Morgan Stanley ($17.0B), Merrill Lynch ($16.9B), Edward Jones ($13.1B), UBS ($9.7B), Ameriprise ($9.6B)",
            "All top 5 majors <5% share despite largest markets = structural underserving of largest accounts",
            "Concentration risk: Top 5 brokers = 49.7% of Firm X sales ($2.81B of $5.66B). Extreme sales concentration risk.",
            "Zero-client brokers: 146 of 443 (33%) have $0 Firm X sales. Beyond 11 white-space targets (p90), additional 135 brokers = tier-2 prospect list.",
            "Broker share distribution: Median 0.96% (50% below 1%); extreme right-skew (highest = Ensemble Financial Services 100%).",
        ],
        FIGURES_DIR / "03_broker_gap_top10.png",
        two_column=True,
    )

    # Slide 9: Fund Category Analysis
    add_content_slide(
        prs,
        "Fund Categories: Coverage & Strength",
        [
            "Breadth KPI: 32 of 51 categories (62.7%) have any Firm X share. 19 categories = zero share.",
            "Depth KPI: Only 6 categories (11.8%) exceed 10% share. Only 2 categories (3.9%) exceed 20%.",
            "Firm X strengths: Small Value (40.9%), Mid-Cap Blend (21.2%), Small Blend (19.9%)",
            "Critical gaps: Muni Bonds (0.54% share, $15.5B market), Foreign Large Growth (0.00%, $3.65B), World Stock (0.55%, $3.69B)",
            "Concentration: Top 5 categories = 47.3% of gap ($62.5B). Top 10 = 70.2% of gap ($92.5B).",
        ],
        FIGURES_DIR / "02_category_gap_top15.png",
        two_column=True,
    )

    # Slide 10: White-Space Targets
    add_content_slide(
        prs,
        "White-Space Targets: 11 Zero-Sales Opportunities",
        [
            "Definition: Broker-territory pairs with $0 Firm X sales but >$21.3M opportunity gap (p90 threshold)",
            "Aggregate: $585M total opportunity across 11 targets. All IBD channel (potential systemic IBD coverage gap).",
            "Top targets (requiring validation):",
            "  • Barclays Capital / I48: $205M ($0 sales) — top opportunity",
            "  • CapFinancial / I26: $110M",
            "  • BB&T Investment / I26: $36M",
            "Territory concentration: 4 of 11 in I50 (Northwestern, MML, Baird, Hilliard). I50 = 2.02% share territory.",
            "Action: Validate relationship status (truly $0 or data gap?), assess shelf-access barriers, prioritize by opportunity size.",
        ],
        FIGURES_DIR / "05_opportunity_targets.png",
        two_column=True,
    )

    # Slide 11: Geography & Cross-Dimensional Insights
    add_content_slide(
        prs,
        "Geography & Cross-Dimensional Insights",
        [
            "Geographic concentration: Top 10 ZIPs = only 5.3% of gap. Top 100 ZIPs = 25.5%. Geography NOT a limiting factor.",
            "Top ZIPs: 90067 (Century City, $915M, 2.9% share), 60606 (Chicago Loop, $883M, 1.2%), 30326 (Atlanta Buckhead, $746M, 4.0%)",
            "Broker × Category hotspots: Edward Jones/Multi Asset Alloc ($2.92B gap, 2.0% share); Merrill/Muni Bonds ($2.20B, 0.69%)",
            "Territory × Category: Muni Bonds dominates across territories (W03 $479.5M, I19 $472.6M, W18 $428.6M = systemic, not broker-specific)",
            "Channel × Category: IBD strength in Foreign Large Value (+1,571 bps), Europe Stock (+1,442 bps). Wirehouse strength in traditional equities.",
        ],
        FIGURES_DIR / "07_channel_category_divergence.png",
        two_column=True,
    )

    # Slide 12: Data Quality & Caveats
    add_content_slide(
        prs,
        "Data Quality & Caveats",
        [
            "Negative flows: 39 rows negative client; 786 rows negative opportunity (treated as redemptions/refunds, retained as reported)",
            "Anomalies: 797 rows client > opportunity (likely reporting-window misalignment, retained, <1% of rows)",
            "Unresolved broker names: 3,903 rows (0.2%) with unresolvable decoder match. Excluded from broker analysis; included in territory/category totals.",
            "Zero-opportunity rows: 760,487 (43.4%) have no market present. Market share = NULL (correct treatment).",
            "Pipeline validation: 100% lossless (zero rows/dollars lost raw → bronze → silver → gold).",
            "Temporal limitation: Single quarter. Seasonality unknown; multi-quarter data needed for trend confidence.",
        ],
    )

    # Slide 13: Recommended Next Steps
    add_content_slide(
        prs,
        "Recommended Next Steps",
        [
            "Immediate (weeks): Sales leadership validation of 11 white-space targets; assess relationship status and shelf-access barriers.",
            "Short-term (2-4 weeks): Muni Bonds product/distribution audit; Foreign Large Growth roadmap assessment.",
            "Medium-term (6-12 months): Account plans for top 5 brokers; territory-level share targets; Wirehouse best-practice replication study.",
            "Backlog: Multi-quarter trend analysis (seasonality); advisor-level deep dive (if data available); reason-for-absence study (competitive intelligence).",
            "Success metrics: White-space activation rate; Muni Bonds share trajectory; top 5 broker share gains; territory penetration breadth.",
        ],
    )

    # Slide 14: Closing
    add_content_slide(
        prs,
        "Key Takeaway",
        [
            "Firm X has $131.7B in addressable opportunity on a $137.4B market. Opportunity is concentrated by broker (10 brokers = 73%) but distributed by geography.",
            "Highest-ROI actions: (1) validate white-space targets, (2) assess product gaps in Muni/Foreign growth, (3) deepen at 5 major brokers.",
            "Execution challenges: Single-quarter visibility; product/distribution gaps hypothesis requires validation; advisor-level factors unknown.",
            "Next phase: Prioritized testing of top 3 actions; multi-quarter trend data; advisor-level and reason-for-absence research.",
        ],
    )

    # === APPENDIX SLIDES ===

    # A1: Broker Rankings (top 20, no truncation)
    broker_top20 = golds["broker"].nlargest(20, "opportunity_gap")
    broker_content = ["Top 20 Brokers by Sales Gap:\n"]
    for idx, (_, row) in enumerate(broker_top20.iterrows(), 1):
        broker_name = row['broker_name']
        if len(broker_name) > 40:
            broker_name = broker_name[:37] + "..."
        broker_content.append(
            f"{idx:2d}. {broker_name:40s} | Gap: ${row['opportunity_gap']/1e9:5.2f}B | Share: {row['market_share_pct']*100:5.2f}%"
        )
    add_content_slide(prs, "APPENDIX A1: Broker Rankings (Top 20)", broker_content)

    # A2: Territory Rankings (sorted by share, worst first)
    territory_sorted = golds["territory"].sort_values("market_share_pct", ascending=True)
    territory_content = ["All 71 Territories by Share (worst to best):\n"]
    for idx, (_, row) in enumerate(territory_sorted.head(20).iterrows(), 1):
        territory_content.append(
            f"{idx:2d}. Territory {row['territory']:3s} ({row['channel']:9s}) | Share: {row['market_share_pct']*100:5.2f}% | Gap: ${row['opportunity_gap']/1e9:5.2f}B"
        )
    add_content_slide(prs, "APPENDIX A2: Territory Rankings (Bottom 20 by Share)", territory_content)

    # A3: Category Rankings (by share, best to worst)
    category_sorted = golds["category"].sort_values("market_share_pct", ascending=False)
    category_content = ["All 51 Categories by Share (best to worst):\n"]
    for idx, (_, row) in enumerate(category_sorted.iterrows(), 1):
        cat_name = row['category_name']
        if len(cat_name) > 28:
            cat_name = cat_name[:25] + "..."
        category_content.append(
            f"{idx:2d}. {cat_name:28s} | Share: {row['market_share_pct']*100:5.2f}% | Gap: ${row['opportunity_gap']/1e9:5.2f}B"
        )
    add_content_slide(prs, "APPENDIX A3: Category Rankings (All 51)", category_content)

    # A4: White-Space Targets (full list, no truncation)
    ws_sorted = golds["opportunity_gaps"].sort_values("opportunity_gap", ascending=False)
    ws_content = ["All 11 White-Space Targets (Zero-Sales, High-Opportunity):\n"]
    for idx, (_, row) in enumerate(ws_sorted.iterrows(), 1):
        broker_name = row['broker_name']
        if len(broker_name) > 35:
            broker_name = broker_name[:32] + "..."
        ws_content.append(
            f"{idx:2d}. {broker_name:35s} / {row['territory']} | Opp: ${row['opportunity_gap']/1e6:6.1f}M | Sales: $0"
        )
    add_content_slide(prs, "APPENDIX A4: White-Space Targets (All 11)", ws_content)

    # A5: KPI Definitions & Formulas
    add_content_slide(
        prs,
        "APPENDIX A5: KPI Definitions & Methodology",
        [
            "Market Share % = Sales / Opportunity (NULL where Opportunity = $0; indicates no market present)",
            "Sales Gap = Opportunity - Sales (dollar-valued unrealized sales; always ≥ 0 at row level)",
            "Broker Concentration = Top-N brokers' sales gap as % of total gap (e.g., top 10 = 72.7%)",
            "Territory Penetration = % of territories with <5% market share (81.7% = near-universal underperformance)",
            "White-Space Threshold = p90 gap quantile ($21.3M) AND sales = $0 (11 targets identified)",
            "All rankings: data-derived, no hard-coded business thresholds. All nulls propagated (no imputation).",
        ],
    )

    # A6: Q&A Preparation
    add_content_slide(
        prs,
        "APPENDIX A6: Likely Follow-Up Questions",
        [
            "Q: Why believe Muni is product gap, not sales execution gap?  A: 0.64% (IBD) and 0.41% (WH) both near-zero across all major brokers and territories = structural issue.",
            "Q: Why Wirehouse outperforms in Small Value if overall underperforming?  A: Likely product-mix effect. Wirehouse advisors favor traditional equities; Firm X weighted to IBD-favoring international.",
            "Q: Why prioritize $585M white-space before $15.5B Muni gap?  A: White-space = weeks, shelf placement. Muni = months, requires product assessment. Parallel execution optimal.",
            "Q: Single-quarter data confidence level?  A: Sufficient for structural/concentration insights (broker top-10 unlikely random). Insufficient for trend/seasonality (multi-quarter needed).",
            "Q: What would you do with advisor-level data?  A: Decompose territory gap by sales rep; identify top/bottom performers; replicate best practices; assess rep tenure/product mix correlation.",
        ],
    )

    # Save
    prs.save(str(REPORTS_DIR / "presentation.pptx"))
    print(f"✓ PowerPoint presentation written: {REPORTS_DIR / 'presentation.pptx'}")
    print(f"   14 main slides + 6 appendix slides = 20 total slides")
    print(f"   KPI-first: Dashboard → Findings → Priority Stack → Methodology → Analysis → Geography → QA → Next Steps")


def main():
    """Generate PowerPoint presentation."""
    sys.stdout.reconfigure(encoding="utf-8")
    print("Generating final KPI-first PowerPoint presentation...")

    golds = load_golds()
    print("✓ Gold tables loaded")

    generate_presentation(golds)

    print("\n" + "=" * 70)
    print("✅ Final presentation ready — all 7 fixes applied")
    print("=" * 70)


if __name__ == "__main__":
    main()
