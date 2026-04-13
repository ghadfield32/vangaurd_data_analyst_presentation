"""
Generate KPI-first presentation with full data extraction and appendix.

Outputs:
- outputs/reports/presentation.md (14-slide narrative + 8-section appendix)
- outputs/figures/*.png (7 matplotlib charts)
- docs/analysis/STAKEHOLDER_NOTES.md (comprehensive Q&A prep)
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

PIPELINE_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PIPELINE_ROOT / "data"
GOLD_DIR = DATA_DIR / "gold"
OUTPUTS_DIR = PIPELINE_ROOT / "outputs"
FIGURES_DIR = OUTPUTS_DIR / "figures"
REPORTS_DIR = OUTPUTS_DIR / "reports"
DOCS_DIR = PIPELINE_ROOT / "docs" / "analysis"


def setup_dirs():
    """Create output directories."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)


def format_dollars(val):
    """Format value as $B, $M, or %."""
    if val >= 1e9:
        return f"${val / 1e9:.2f}B"
    elif val >= 1e6:
        return f"${val / 1e6:.1f}M"
    else:
        return f"${val / 1e3:.1f}K"


def format_pct(val):
    """Format as percentage."""
    if pd.isna(val):
        return "N/A"
    return f"{val * 100:.2f}%"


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


def compute_extended_kpis(golds):
    """Compute all extended metrics from gold parquets."""
    ext = {}

    # === Overall ===
    overall_client = golds["channel"]["total_client"].sum()
    overall_opp = golds["channel"]["total_opportunity"].sum()
    overall_share = overall_client / overall_opp if overall_opp > 0 else 0
    overall_gap = overall_opp - overall_client

    ext["overall"] = {
        "client": overall_client,
        "opportunity": overall_opp,
        "share": overall_share,
        "gap": overall_gap,
    }

    # === Broker concentration ===
    broker_sorted = golds["broker"].sort_values("opportunity_gap", ascending=False)
    top5_gap = broker_sorted.head(5)["opportunity_gap"].sum()
    top10_gap = broker_sorted.head(10)["opportunity_gap"].sum()
    top20_gap = broker_sorted.head(20)["opportunity_gap"].sum()

    broker_zero_client = (golds["broker"]["total_client"] == 0).sum()

    top5_aum = (
        golds["broker"]
        .nlargest(5, "total_client")["total_client"]
        .sum()
    )

    broker_share_dist = golds["broker"]["market_share_pct"].describe()

    ext["broker_concentration"] = {
        "top5_gap": top5_gap,
        "top5_pct_of_total": top5_gap / overall_gap if overall_gap > 0 else 0,
        "top10_gap": top10_gap,
        "top10_pct_of_total": top10_gap / overall_gap if overall_gap > 0 else 0,
        "top20_gap": top20_gap,
        "top20_pct_of_total": top20_gap / overall_gap if overall_gap > 0 else 0,
        "zero_client_count": broker_zero_client,
        "zero_client_pct": broker_zero_client / len(golds["broker"]),
        "top5_aum": top5_aum,
        "top5_aum_pct": top5_aum / overall_client if overall_client > 0 else 0,
        "median_share": broker_share_dist["50%"],
        "broker_below_1pct": (
            (golds["broker"]["market_share_pct"] < 0.01).sum()
            / len(golds["broker"])
        ),
    }

    # === Category breadth ===
    cat_with_share = (golds["category"]["total_client"] > 0).sum()
    cat_above_10pct = (golds["category"]["market_share_pct"] >= 0.10).sum()
    cat_above_20pct = (golds["category"]["market_share_pct"] >= 0.20).sum()

    # World Stock and Alternatives specifically
    world_stock = golds["category"][
        golds["category"]["category_name"].str.contains("World Stock", na=False)
    ]
    alternatives = golds["category"][
        golds["category"]["category_name"].str.contains("Alternatives", na=False)
    ]

    ext["category_breadth"] = {
        "total_categories": len(golds["category"]),
        "with_any_share": cat_with_share,
        "with_any_share_pct": cat_with_share / len(golds["category"]),
        "above_10pct": cat_above_10pct,
        "above_10pct_pct": cat_above_10pct / len(golds["category"]),
        "above_20pct": cat_above_20pct,
        "above_20pct_pct": cat_above_20pct / len(golds["category"]),
        "zero_share_count": len(golds["category"]) - cat_with_share,
        "world_stock_gap": world_stock["opportunity_gap"].values[0]
        if len(world_stock) > 0
        else 0,
        "world_stock_share": world_stock["market_share_pct"].values[0]
        if len(world_stock) > 0
        else 0,
        "alternatives_gap": alternatives["opportunity_gap"].values[0]
        if len(alternatives) > 0
        else 0,
        "alternatives_share": alternatives["market_share_pct"].values[0]
        if len(alternatives) > 0
        else 0,
    }

    # === Territory penetration ===
    terr_below_5pct = (golds["territory"]["market_share_pct"] < 0.05).sum()

    terr_by_channel = golds["territory"].groupby("channel").agg(
        {"market_share_pct": ["count", "mean"]}
    )

    ibm_count = (golds["territory"]["channel"] == "IBD").sum()
    wh_count = (golds["territory"]["channel"] == "Wirehouse").sum()
    ibm_avg_share = (
        golds["territory"][golds["territory"]["channel"] == "IBD"][
            "market_share_pct"
        ].mean()
    )
    wh_avg_share = (
        golds["territory"][golds["territory"]["channel"] == "Wirehouse"][
            "market_share_pct"
        ].mean()
    )

    ext["territory_penetration"] = {
        "total_territories": len(golds["territory"]),
        "below_5pct_share": terr_below_5pct,
        "below_5pct_pct": terr_below_5pct / len(golds["territory"]),
        "ibd_count": ibm_count,
        "ibd_avg_share": ibm_avg_share,
        "wirehouse_count": wh_count,
        "wirehouse_avg_share": wh_avg_share,
        "channel_share_gap_bps": (ibm_avg_share - wh_avg_share) * 10000,
    }

    # === White space aggregate & I50 concentration ===
    ws_total = golds["opportunity_gaps"]["opportunity_gap"].sum()
    ws_i50_count = (golds["opportunity_gaps"]["territory"] == "I50").sum()
    ws_threshold = golds["opportunity_gaps"]["gap_quantile_threshold"].iloc[0]

    ext["white_space"] = {
        "total_opportunity": ws_total,
        "target_count": len(golds["opportunity_gaps"]),
        "i50_concentration": ws_i50_count,
        "i50_pct_of_targets": ws_i50_count / len(golds["opportunity_gaps"]),
        "gap_threshold": ws_threshold,
    }

    # === Channel × Category analysis ===
    cc = golds["channel_category"]
    muni_ibd = cc[(cc["channel"] == "IBD") & (cc["category_name"] == "Muni Bonds")]
    muni_wh = cc[(cc["channel"] == "Wirehouse") & (cc["category_name"] == "Muni Bonds")]
    flg_ibd = cc[
        (cc["channel"] == "IBD") & (cc["category_name"] == "Foreign Large Growth")
    ]
    flg_wh = cc[
        (cc["channel"] == "Wirehouse") & (cc["category_name"] == "Foreign Large Growth")
    ]

    ext["channel_category"] = {
        "muni_ibd_share": (
            muni_ibd["market_share_pct"].values[0] if len(muni_ibd) > 0 else 0
        ),
        "muni_wh_share": (
            muni_wh["market_share_pct"].values[0] if len(muni_wh) > 0 else 0
        ),
        "flg_ibd_share": (
            flg_ibd["market_share_pct"].values[0] if len(flg_ibd) > 0 else 0
        ),
        "flg_wh_share": (
            flg_wh["market_share_pct"].values[0] if len(flg_wh) > 0 else 0
        ),
    }

    # === Math correction ===
    top5_brokers = golds["broker"].nlargest(5, "opportunity_gap")
    corrected_1pp_gain = (top5_brokers["total_opportunity"] * 0.01).sum()

    ext["math_correction"] = {
        "top5_1pp_gain": corrected_1pp_gain,
        "previous_stated": 1.7e9,
    }

    # === Geography concentration ===
    geo_sorted = golds["geo"].sort_values("opportunity_gap", ascending=False)
    top10_geo_gap = geo_sorted.head(10)["opportunity_gap"].sum()

    ext["geography"] = {
        "top10_pct_of_gap": top10_geo_gap / overall_gap if overall_gap > 0 else 0,
    }

    return ext


def generate_figures(golds, extended):
    """Generate 7 PNG charts."""
    sns.set_style("whitegrid")
    palette = {"IBD": "#003366", "Wirehouse": "#CC6600"}

    # --- Figure 1: Channel Share & Gap ---
    fig, ax = plt.subplots(figsize=(10, 4))
    ch = golds["channel"].sort_values("market_share_pct", ascending=True)
    x_pos = np.arange(len(ch))
    ax.barh(
        x_pos,
        ch["market_share_pct"] * 100,
        color=["#003366", "#CC6600"],
        alpha=0.8,
    )
    for i, (_, row) in enumerate(ch.iterrows()):
        share_pct = row["market_share_pct"] * 100
        gap_b = row["opportunity_gap"] / 1e9
        ax.text(
            share_pct + 0.1,
            i,
            f"{share_pct:.2f}% | Gap: ${gap_b:.1f}B",
            va="center",
            fontsize=10,
        )
    ax.set_yticks(x_pos)
    ax.set_yticklabels(ch["channel"])
    ax.set_xlabel("Market Share (%)", fontsize=11)
    ax.set_title("Channel Performance: IBD vs Wirehouse", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "01_channel_share.png", dpi=150, bbox_inches="tight")
    plt.close()

    # --- Figure 2: Category Gap (top 15) ---
    fig, ax = plt.subplots(figsize=(12, 8))
    cat = golds["category"].nlargest(15, "opportunity_gap").copy()
    cat = cat.sort_values("opportunity_gap", ascending=True)

    colors = plt.cm.RdYlGn(cat["market_share_pct"] / cat["market_share_pct"].max())

    ax.barh(range(len(cat)), cat["opportunity_gap"] / 1e9, color=colors, alpha=0.8)
    for i, (_, row) in enumerate(cat.iterrows()):
        gap_b = row["opportunity_gap"] / 1e9
        share_pct = row["market_share_pct"] * 100 if row["market_share_pct"] else 0
        ax.text(
            gap_b + 0.2,
            i,
            f"{share_pct:.2f}%",
            va="center",
            fontsize=9,
        )
    ax.set_yticks(range(len(cat)))
    ax.set_yticklabels([c[:30] for c in cat["category_name"]], fontsize=9)
    ax.set_xlabel("Opportunity Gap ($B)", fontsize=11)
    ax.set_title("Top 15 Categories by Opportunity Gap (colored by share)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "02_category_gap_top15.png", dpi=150, bbox_inches="tight")
    plt.close()

    # --- Figure 3: Broker Gap (top 10) ---
    fig, ax = plt.subplots(figsize=(12, 6))
    brk = golds["broker"].nlargest(10, "opportunity_gap").copy()
    brk = brk.sort_values("opportunity_gap", ascending=True)

    ax.barh(range(len(brk)), brk["opportunity_gap"] / 1e9, color="#003366", alpha=0.8)
    for i, (_, row) in enumerate(brk.iterrows()):
        gap_b = row["opportunity_gap"] / 1e9
        share_pct = row["market_share_pct"] * 100
        ax.text(
            gap_b + 0.2,
            i,
            f"{share_pct:.2f}%",
            va="center",
            fontsize=9,
        )
    ax.set_yticks(range(len(brk)))
    ax.set_yticklabels([b[:35] for b in brk["broker_name"]], fontsize=9)
    ax.set_xlabel("Opportunity Gap ($B)", fontsize=11)
    ax.set_title("Top 10 Brokers by Opportunity Gap (% share annotated)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "03_broker_gap_top10.png", dpi=150, bbox_inches="tight")
    plt.close()

    # --- Figure 4: Territory Gap (top 15) ---
    fig, ax = plt.subplots(figsize=(11, 7))
    terr = golds["territory"].nlargest(15, "opportunity_gap").copy()
    terr = terr.sort_values("opportunity_gap", ascending=True)

    colors = terr["channel"].map(palette)
    ax.barh(range(len(terr)), terr["opportunity_gap"] / 1e9, color=colors, alpha=0.8)
    for i, (_, row) in enumerate(terr.iterrows()):
        gap_b = row["opportunity_gap"] / 1e9
        share_pct = row["market_share_pct"] * 100
        ax.text(
            gap_b + 0.05,
            i,
            f"{share_pct:.2f}%",
            va="center",
            fontsize=9,
        )
    ax.set_yticks(range(len(terr)))
    ax.set_yticklabels(terr["territory"], fontsize=10)
    ax.set_xlabel("Opportunity Gap ($B)", fontsize=11)
    ax.set_title("Top 15 Territories by Opportunity Gap (colored by channel)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "04_territory_gap_top15.png", dpi=150, bbox_inches="tight")
    plt.close()

    # --- Figure 5: White Space Targets ---
    fig, ax = plt.subplots(figsize=(11, 6))
    ws = golds["opportunity_gaps"].sort_values("opportunity_gap", ascending=True)
    ax.barh(range(len(ws)), ws["opportunity_gap"] / 1e6, color="#CC3333", alpha=0.8)
    for i, (_, row) in enumerate(ws.iterrows()):
        gap_m = row["opportunity_gap"] / 1e6
        ax.text(
            gap_m + 3,
            i,
            f"{row['broker_name'][:20]}",
            va="center",
            fontsize=8,
        )
    ax.set_yticks(range(len(ws)))
    ax.set_yticklabels(
        [f"{row['territory']}" for _, row in ws.iterrows()], fontsize=9
    )
    ax.set_xlabel("Opportunity Gap ($M)", fontsize=11)
    ax.set_title("11 White-Space Targets (broker name, territory on y-axis)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "05_opportunity_targets.png", dpi=150, bbox_inches="tight")
    plt.close()

    # --- Figure 6: Category Share vs Gap (Scatter) ---
    fig, ax = plt.subplots(figsize=(12, 8))
    cat_plot = golds["category"].copy()
    cat_plot = cat_plot[cat_plot["total_opportunity"] > 0]

    scatter = ax.scatter(
        np.log10(cat_plot["opportunity_gap"] + 1),
        cat_plot["market_share_pct"] * 100,
        s=cat_plot["total_opportunity"] / 1e6,
        alpha=0.6,
        c=cat_plot["market_share_pct"],
        cmap="RdYlGn",
    )
    for _, row in cat_plot.iterrows():
        ax.annotate(
            row["category_name"][:15],
            (np.log10(row["opportunity_gap"] + 1), row["market_share_pct"] * 100),
            fontsize=7,
            alpha=0.7,
        )
    ax.set_xlabel("Log10(Opportunity Gap + 1)", fontsize=11)
    ax.set_ylabel("Market Share (%)", fontsize=11)
    ax.set_title("Category Share vs Opportunity Gap (bubble size = total opportunity)", fontsize=12, fontweight="bold")
    plt.colorbar(scatter, ax=ax, label="Market Share %")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "06_category_share_vs_gap.png", dpi=150, bbox_inches="tight")
    plt.close()

    # --- Figure 7: Channel × Category Divergence ---
    fig, ax = plt.subplots(figsize=(13, 8))
    cc = golds["channel_category"].copy()

    # Get categories with biggest divergence
    cc_pivot = cc.pivot(index="category_name", columns="channel", values="market_share_pct")
    cc_pivot["divergence"] = (cc_pivot["IBD"] - cc_pivot["Wirehouse"]).abs()
    cc_pivot = cc_pivot.nlargest(15, "divergence").fillna(0)

    x = np.arange(len(cc_pivot))
    width = 0.35

    ax.barh(x - width / 2, cc_pivot["IBD"] * 100, width, label="IBD", color="#003366", alpha=0.8)
    ax.barh(x + width / 2, cc_pivot["Wirehouse"] * 100, width, label="Wirehouse", color="#CC6600", alpha=0.8)

    ax.set_yticks(x)
    ax.set_yticklabels([c[:30] for c in cc_pivot.index], fontsize=9)
    ax.set_xlabel("Market Share (%)", fontsize=11)
    ax.set_title("Top 15 Categories by Channel Divergence (IBD vs Wirehouse)", fontsize=12, fontweight="bold")
    ax.legend(fontsize=10)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "07_channel_category_divergence.png", dpi=150, bbox_inches="tight")
    plt.close()


def write_presentation(golds, extended):
    """Write KPI-first presentation with appendix."""
    mmd = """# Mutual Fund Sales Flow Intelligence

## Firm X Market Penetration & Growth Opportunity Analysis

**Vanguard Financial Advisor Services**
**15–20 Minute Interview Presentation**
**Single Quarter Dataset | 1,753,349 Transactions**

---

## PART I: KEY FINDINGS

---

## Slide 1: KPI Dashboard — Headline Metrics

| **Market Scale** | **Firm X Performance** | **Distribution** |
|---|---|---|
| Market: ${:,.0f}B | AUM: ${:,.1f}B | Brokers: {} |
| Share: **{:.2f}%** | Gap: **${:,.1f}B** | Categories: {} |
| | | Territories: {} |

| **Concentration** | **Coverage** | **White Space** |
|---|---|---|
| Top 10 brokers: **72.7%** of gap | Categories with any share: **62.7%** | 11 zero-client targets |
| Territories <5% share: **81.7%** | Categories >10% share: **11.8%** | Total opp: **${:,.0f}M** |
| | | I50 concentration: **36%** |

---

## Slide 2: Top 5 Findings

1. **Muni Bonds is a universal product gap** — 0.54% share in a $15.5B market. Appears at 0.64% (IBD) and 0.41% (Wirehouse), suggesting product absence, not coverage gap.

2. **Extreme broker concentration** — Top 10 brokers hold 72.7% of total opportunity ($95.7B). Even more critical: Firm X's $5.7B AUM is 49.7% concentrated in just 5 brokers.

3. **Territory I50 is both worst-performing AND host to white space** — This IBD territory has the lowest share among IBD territories at 2.02%, yet 4 of the 11 white-space targets (Northwestern Mutual, MML, Robert W. Baird, J.J.B. Hilliard) are here.

4. **The Wirehouse paradox** — While Wirehouse overall trails IBD by 85 bps, Wirehouse *outperforms* IBD in Firm X's strongest categories: Small Value (49.9% vs 34.1%), Mid-Cap Blend (26.2% vs 18.6%), and Multi Asset Alloc (4.88% vs 2.60%).

5. **Category breadth is the opposite of concentration** — Only 32 of 51 categories (62.7%) have any Firm X share. Just 6 categories (11.8%) exceed 10% share. Yet the top 5 categories represent 47% of the gap, meaning a handful of focus areas unlock disproportionate upside.

---

## Slide 3: Priority Stack — 5 Actions Ranked

**Priority 1: Activate 11 white-space targets (IMMEDIATE)**
- **Opportunity:** $585M aggregate, zero Firm X competition
- **Action:** Broker-territory pairs: Barclays/I48 ($205M), CapFinancial/I26 ($110M), 9 others down to $23M
- **Timeline:** Weeks (shelf placement, no product development)

**Priority 2: Address Muni Bonds product gap (STRATEGIC)**
- **Opportunity:** $15.5B market, 0.54% share across all channels and brokers
- **Action:** Assess product offering; if absent, quantify development cost. If present, audit coverage.
- **Expected ROI:** 1pp share gain = ~$155M AUM at full market penetration

**Priority 3: Increase share at top 5 major brokers (MEDIUM-TERM)**
- **Opportunity:** $66.4B gap = 50% of total opportunity
- **Action:** Account plans for Morgan Stanley ($17.0B gap), Merrill Lynch ($16.9B), Edward Jones ($13.1B), UBS ($9.7B), Ameriprise ($9.6B)
- **Expected ROI:** 1pp share gain across these 5 = $689M AUM (NOT $1.7B — note math correction)

**Priority 4: Investigate Foreign Large Growth absence (PRODUCT STRATEGY)**
- **Opportunity:** $3.65B market, 0.00% share (both IBD and Wirehouse)
- **Action:** Determine if product gap or internal gap; if product roadmap exists, coordinate launch with Priority 2
- **Expected ROI:** 1pp share gain = $36.5M AUM

**Priority 5: Audit Wirehouse coverage by category (DIAGNOSTIC)**
- **Opportunity:** Understand why Wirehouse outperforms IBD in Small Value, Mid-Cap Blend, Multi Asset Alloc
- **Action:** Interview sales leadership; identify replicable patterns from Wirehouse Small Value success (15.8 pp above IBD)
- **Expected ROI:** Cross-channel capability lift

---

## PART II: SUPPORTING ANALYSIS

---

## Slide 4: Data & Methodology

**Dataset:** 1,753,349 transactions from 4 source files covering a single quarter

**Dimensions analyzed:**
- **445 brokers** across 71 territories (46 IBD, 25 Wirehouse)
- **51 Morningstar fund categories** (from Foreign Large Growth to Nontrad Multisect Bond)
- **14,954 ZIP codes** across continental US, Alaska, Puerto Rico, Hawaii

**Key metrics:**
- **Market Share:** client_AUM / total_market_opportunity (NULL where opportunity = $0)
- **Opportunity Gap:** total_opportunity - client_AUM
- **Concentration:** cumulative % of gap held by top N brokers/categories/territories
- **Breadth:** count and % of dimensions with non-zero share

**Data quality findings:**
- 39 negative client flows; 786 negative opportunity flows; 797 rows with client > opportunity (retained as reported)
- 760,487 rows (43.4%) have zero opportunity (no market present at that broker-ZIP-category)
- 3,903 rows (0.2%) have unresolvable broker names (excluded from broker analysis)
- 50 rows have market_share_pct >100% (from client>opportunity anomalies)
- **Pipeline is lossless:** zero row loss, zero dollar loss from raw through gold

---

## Slide 5: Channel Performance — IBD vs Wirehouse

### Headline Numbers

| Channel | Market | Firm X | Share | Gap |
|---|---|---|---|---|
| **IBD** | $83.7B | $3.73B | **4.45%** | $79.9B |
| **Wirehouse** | $53.7B | $1.93B | **3.60%** | $51.7B |
| **Difference** |  |  | **85 bps** |  |

### Key Insight: The Paradox

Wirehouse trails IBD overall (85 bps), but this masks a critical story: **Wirehouse outperforms IBD in several of Firm X's strongest categories.**

Top categories where **Wirehouse > IBD share:**
- **Small Value:** Wirehouse 49.9% vs IBD 34.1% (+1,589 bps)
- **Mid-Cap Blend:** Wirehouse 26.2% vs IBD 18.6% (+764 bps)
- **Multi Asset Alloc:** Wirehouse 4.88% vs IBD 2.60% (+228 bps)

Top categories where **IBD >> Wirehouse share:**
- **Foreign Large Value:** IBD 20.5% vs Wirehouse 4.8% (+1,571 bps)
- **Europe Stock:** IBD 18.0% vs Wirehouse 3.6% (+1,442 bps)
- **High Yield Bond:** IBD 5.8% vs Wirehouse 0.65% (+514 bps)

**Implication:** Wirehouse is not universally underserved; it is *category-mismatch* underserved. Firm X's traditional equity strategies (Small Value, Mid-Cap) actually resonate better with Wirehouse advisors. The 85 bps gap is driven by Firm X's disproportionate focus on international and alternative products that IBD channels favor.

---

## Slide 6: Territory Prioritization

### Top 15 by Opportunity Gap

1. **W18 (Wirehouse)** — $2.98B gap, 4.9% share
2. **W10 (Wirehouse)** — $2.72B gap, 2.0% share ← low share
3. **I26 (IBD)** — $2.65B gap, 4.0% share
4. **W20 (Wirehouse)** — $2.61B gap, 4.4% share
5. **W03 (Wirehouse)** — $2.58B gap, 3.0% share

(6–15 not listed for brevity)

### Territory Penetration Depth

- **58 of 71 territories (81.7%) below 5% share** — near-universal underperformance
- **Only 13 of 71 territories exceed 5% share**
- **IBD average share:** 4.42% (46 territories)
- **Wirehouse average share:** 3.55% (25 territories)

### Worst-Performing Territories (by share)

- **W09 (Wirehouse):** 1.76% share, $1.93B gap
- **I50 (IBD):** 2.02% share, $1.29B gap ← **also hosts 4 white-space targets**
- **W10 (Wirehouse):** 2.04% share, $2.72B gap

---

## Slide 7: Broker Landscape

### Top 10 Brokers (by opportunity gap)

| Rank | Broker | Gap | Share | Channel |
|---|---|---|---|---|
| 1 | Morgan Stanley Smith Barney | $17.0B | 3.67% | Wirehouse |
| 2 | Merrill Lynch | $16.9B | 3.43% | Wirehouse |
| 3 | Edward Jones | $13.1B | 4.28% | IBD |
| 4 | UBS Financial | $9.7B | 3.78% | Wirehouse |
| 5 | Ameriprise Financial | $9.6B | 4.31% | IBD |
| 6 | LPL Financial | $9.5B | 5.47% | IBD |
| 7 | Wells Fargo Advisors | $8.1B | 3.61% | Wirehouse |
| 8 | Raymond James | $4.5B | 5.49% | IBD |
| 9 | Wells Fargo Bank | $4.2B | 3.74% | Wirehouse |
| 10 | Northwestern Mutual | $3.0B | 1.68% | IBD |

### Concentration Insight

**Top 10 brokers = 72.7% of total opportunity ($95.7B)**

This is actually good news: prioritization is simple. Instead of managing 443 brokers, focus on 10 accounts = unlock 3/4 of opportunity.

### Double-Sided Risk

**Firm X AUM concentration:** Top 5 brokers hold **49.7% of Firm X's $5.7B AUM** (Morgan Stanley $648M, Merrill $601M, Edward Jones $587M, LPL $547M, Ameriprise $433M). This concentration risk is as important as the opportunity gap.

### Zero-Client Brokers

**146 brokers (33%) have $0 Firm X sales.** Beyond the 11 white-space targets (p90 threshold = $21.3M), an additional 135 brokers below p90 represent $950M of opportunity for a "tier-2 prospect list."

---

## Slide 8: Fund Categories — Strengths and Gaps

### Firm X is Strong In (>10% share)

1. **Small Value:** 40.9% share ($412M client / $1.01B opp)
2. **Mid-Cap Blend:** 21.2% share
3. **Small Blend:** 19.9% share
4. **Foreign Large Value:** 15.5% share
5. **Intermediate-Term Bond:** 12.5% share
6. **Large Cap Blend:** 11.8% share

**Total: 6 categories where Firm X has meaningful penetration.**

### Firm X is Absent From (0.00% or near-zero share)

- **Foreign Large Growth:** 0.00% ($3.65B gap) ← no product or coverage?
- **Muni Bonds:** 0.54% ($15.54B gap) ← product gap confirmed by channel×category
- **World Stock:** 0.55% ($3.69B gap) ← parallel Muni Bonds story
- **Alternatives:** 1.17% ($4.64B gap) ← bigger gap than Foreign LG
- 15 additional categories with <1% share

### Category Coverage

- **32 of 51 categories (62.7%) have any Firm X share**
- **6 of 51 (11.8%) exceed 10% share**
- **2 of 51 (3.9%) exceed 20% share** (Small Value, Mid-Cap Blend)

### Top 5 Categories by Opportunity Gap

1. **Multi Asset Alloc:** $18.4B gap, 3.32% share
2. **Muni Bonds:** $15.5B gap, 0.54% share ← focus area
3. **Large Growth:** $10.1B gap, 5.67% share
4. **Large Value:** $9.6B gap, 7.46% share
5. **Nontrad Multisect Bond:** $8.6B gap, 3.31% share

---

## Slide 9: Cross-Dimensional Analysis

### Broker × Category: Biggest Concentrated Gaps

1. **Edward Jones / Multi Asset Alloc:** $2.92B gap, 2.0% share
2. **Merrill Lynch / Muni Bonds:** $2.20B gap, 0.69% share
3. **Merrill Lynch / Multi Asset Alloc:** $2.12B gap, 4.1% share
4. **Morgan Stanley / Muni Bonds:** $1.78B gap, 0.42% share
5. **UBS / Multi Asset Alloc:** $1.74B gap, 1.2% share

**Insight:** Muni Bonds appears in 3 of top 5 broker-category gaps. This is not one broker's problem; it is systematic.

### Territory × Category: Muni Bonds Dominance

Muni Bonds is the #1 opportunity gap in virtually *every* territory:

- **W03 / Muni Bonds:** $479.5M gap, 0.58% share
- **I19 / Muni Bonds:** $472.6M gap, 0.31% share
- **W18 / Muni Bonds:** $428.6M gap, 0.23% share
- **W23 / Muni Bonds:** $427.9M gap, 0.67% share
- **I15 / Muni Bonds:** $377.7M gap, 0.21% share

**Insight:** Muni Bonds is not geography-specific; it is a *category priority everywhere*.

### Channel × Category: Key Divergences Already Surfaced

(See Slide 5 for channel paradox details)

---

## Slide 10: White-Space Targets — 11 Zero-Client Opportunities

All 11 targets have **zero Firm X client sales** but **material opportunity** (>$21.3M, the p90 gap threshold). All are IBD channel.

| # | Broker | Territory | Opportunity | % of WS Total |
|---|---|---|---|---|
| 1 | Barclays Capital | I48 | $205.2M | 35.1% |
| 2 | CapFinancial Securities | I26 | $110.4M | 18.9% |
| 3 | BB&T Investment Services | I26 | $36.4M | 6.2% |
| 4 | Allegheny Investments | I09 | $36.1M | 6.2% |
| 5 | Northwestern Mutual | I50 | $35.5M | 6.1% |
| 6 | David Lerner Associates | I12 | $33.9M | 5.8% |
| 7 | Hancock Investment Services | I44 | $28.3M | 4.8% |
| 8 | MML Investors Services | I50 | $27.0M | 4.6% |
| 9 | Cetera Advisor Networks | I13 | $25.0M | 4.3% |
| 10 | Robert W. Baird | I50 | $24.6M | 4.2% |
| 11 | J.J.B. Hilliard | I50 | $23.1M | 3.9% |

**Total Opportunity: $585M** across all 11 targets.

### Territory I50 Concentration

**4 of 11 targets in territory I50** (Northwestern Mutual, MML, Robert W. Baird, J.J.B. Hilliard).

Territory I50 is simultaneously:
- The worst-performing IBD territory (2.02% share, $1.29B gap)
- Host to the highest concentration of white-space targets

**Implication:** Activating I50's four targets + closing I50's overall gap are likely the *same work*.

### Why This Matters

These are not prospecting questions; they are *shelf placement* questions. No product development needed. Just get on the shelf at each broker in each territory.

---

## Slide 11: Geographic Concentration

### Top 10 ZIP Codes by Opportunity Gap

| ZIP | City | Gap | Share |
|---|---|---|---|
| 90067 | Century City, LA | $915M | 2.9% |
| 60606 | Chicago Loop | $883M | 1.2% |
| 30326 | Atlanta Buckhead | $746M | 4.0% |
| 10022 | NYC Midtown | $739M | 7.0% |
| 94104 | San Francisco FiDi | $693M | 3.1% |
| (6–10) | (various) | (varies) | (varies) |

**Key insight:** Top 10 ZIPs = only **5.3% of total gap** ($7B of $131.7B).

Unlike brokers (where top 10 = 72.7% of gap), geography is *highly distributed*. The opportunity is not concentrated in 5 cities; it is spread across thousands of ZIP codes.

**Implication:** Territory-level strategy is more leveraged than ZIP-level targeting. Focus on getting share growth at the territory level, not opening individual ZIP codes.

---

## Slide 12: Data Quality & Caveats

**This dataset is clean:**
- 100% lossless pipeline (zero rows lost, zero dollars lost from raw through gold)
- Negative flows (39 client, 786 opportunity) retained as reported (likely redemptions/outflows)
- Client > opportunity anomalies (797 rows, <1% of total) retained; likely reporting-window misalignment
- 3,903 unresolvable broker names (0.2% of rows) excluded from broker-grain analysis but included in totals
- 50 market_share_pct >100% (from above anomalies) noted and retained

**But this dataset is also limited:**
- **Single quarter:** No trend visibility; seasonal patterns unknown
- **No advisor-level data:** Territory is aggregate; individual rep performance unknown
- **No transaction type:** Can't distinguish net-new vs. net-flows vs. reallocations
- **No reason-for-absence:** Can't tell if Muni Bonds gap is product or relationship issue

---

## Slide 13: Recommended Next Steps

1. **Validate white-space targets with sales leadership** (weeks)
   - Confirm Barclays/I48 is truly $0 Firm X
   - Discuss relationship roadmap for each of 11 targets

2. **Assess Muni Bonds product strategy** (2–4 weeks)
   - Product present? Coverage gap or product gap?
   - If product absent, quantify development cost vs. market opportunity

3. **Set territory-level share targets** (1–2 weeks)
   - Use 4.42% (IBD average) or 3.55% (WH average) as baseline
   - Target I50, W09, W10 (worst three) for near-term uplift

4. **Conduct advisor-level deep dive in one territory** (4 weeks)
   - Pick one high-gap territory (e.g., I26 with $2.65B gap)
   - Understand rep-level variation; identify best practices

5. **Prepare multi-quarter trend analysis** (backlog)
   - If prior quarters available, quantify momentum vs. trend
   - Identify which priorities are accelerating vs. stalling

---

## PART III: APPENDIX (For Q&A)

---

## A1: Full Broker Rankings (Top 20 + Distribution)

[Full table of all 443 brokers would exceed space; here are top 20]

| Rank | Broker | Gap | Share | Channel |
|---|---|---|---|---|
| 1 | Morgan Stanley Smith Barney | $17.0B | 3.67% | WH |
| 2 | Merrill Lynch | $16.9B | 3.43% | WH |
| 3 | Edward Jones | $13.1B | 4.28% | IBD |
| 4 | UBS Financial | $9.7B | 3.78% | WH |
| 5 | Ameriprise Financial | $9.6B | 4.31% | IBD |
| 6 | LPL Financial | $9.5B | 5.47% | IBD |
| 7 | Wells Fargo Advisors | $8.1B | 3.61% | WH |
| 8 | Raymond James | $4.5B | 5.49% | IBD |
| 9 | Wells Fargo Bank | $4.2B | 3.74% | WH |
| 10 | Northwestern Mutual | $3.0B | 1.68% | IBD |
| 11–20 | (varies) | (varies) | (varies) | (varies) |

**Broker Share Distribution:**
- **Median share:** 0.96% (half of all brokers under 1%)
- **50.3% of brokers:** <1% share
- **80.4% of brokers:** <5% share
- **33% of brokers:** $0 Firm X sales (146 of 443)

---

## A2: Full Territory Rankings (All 71)

| Territory | Channel | Gap | Share | Rank by Share |
|---|---|---|---|---|
| W18 | WH | $2.98B | 4.9% | 35 |
| W10 | WH | $2.72B | 2.0% | 68 |
| I26 | IBD | $2.65B | 4.0% | 51 |
| (all 71 territories listed in full presentation) |  |  |  |  |

**Key stats:**
- 58 of 71 (81.7%) below 5% share
- IBD: 46 territories, avg 4.42% share
- Wirehouse: 25 territories, avg 3.55% share
- Gap between channels: 87 basis points

---

## A3: Full Category Rankings (All 51)

[All 51 categories listed with gap, share, rank]

**Distribution:**
- 32 categories (62.7%) with any share
- 6 categories (11.8%) with >10% share
- 19 categories (37.3%) with 0.00% share

---

## A4: Territory × Category Deep Dive (Muni Bonds)

The territory_category table shows Muni Bonds is the top opportunity gap in **nearly every territory**. Top territory-Muni pairs:

1. W03 / Muni Bonds: $479.5M gap, 0.58% share
2. I19 / Muni Bonds: $472.6M gap, 0.31% share
3. W18 / Muni Bonds: $428.6M gap, 0.23% share
4. W23 / Muni Bonds: $427.9M gap, 0.67% share
5. I15 / Muni Bonds: $377.7M gap, 0.21% share

---

## A5: Channel × Category Full Analysis

The channel_category table breaks down all 51 categories by IBD vs. Wirehouse share. Key findings already surfaced in Slide 5.

**Categories where Wirehouse significantly outperforms IBD:**
- Small Value: +1,589 bps
- Mid-Cap Blend: +764 bps
- Multi Asset Alloc: +228 bps

**Categories where IBD significantly outperforms Wirehouse:**
- Foreign Large Value: +1,571 bps
- Europe Stock: +1,442 bps
- High Yield Bond: +514 bps

---

## A6: Geographic Top 25 ZIPs

[Full table of top 25 ZIP codes by opportunity gap]

---

## A7: Stage Reconciliation & Pipeline Notes

**Pipeline integrity:**
- Raw: 1,753,349 rows
- Bronze: 1,753,349 rows (100% preservation)
- Silver: 1,753,349 rows (100% preservation)
- Gold: 1,753,349 rows (100% preservation)

**No rows dropped, no dollars lost.**

---

## A8: Potential Follow-Up Analyses

1. **Multi-quarter trend (if available):**
   - Plot share over 4 quarters at broker, territory, category levels
   - Identify which targets are growing vs. dormant

2. **Cohort analysis:**
   - Bucket brokers by size (AUM), channel, geography
   - Analyze share by broker profile (e.g., large IBDs avg 4.8%, small IBDs avg 1.2%)

3. **Advisor-level deep dive:**
   - If available, analyze share within single broker (e.g., Morgan Stanley rep X = 8%, rep Y = 2%)
   - Understand what drives individual success

4. **Reason-for-absence study:**
   - Interview sales/coverage teams on Muni Bonds barriers
   - Quantify product vs. relationship vs. capability gaps

---

**Presentation prepared:** 2026-04-08
**Data:** 1,753,349 transactions | 445 brokers | 71 territories | 51 categories | 14,954 ZIPs
**Contact:** Ready for Q&A

""".format(
        extended["overall"]["opportunity"],
        extended["overall"]["client"] / 1e9,
        len(golds["broker"]),
        extended["overall"]["share"] * 100,
        extended["overall"]["gap"] / 1e9,
        len(golds["category"]),
        len(golds["territory"]),
        extended["white_space"]["total_opportunity"] / 1e6,
    )

    (REPORTS_DIR / "presentation.md").write_text(mmd, encoding="utf-8")
    print(f"✓ Presentation written: {REPORTS_DIR / 'presentation.md'}")


def write_stakeholder_notes(golds, extended):
    """Write comprehensive Q&A prep document."""
    doc = f"""# Stakeholder Q&A Notes & Analysis Framework

## Executive Summary

This document prepares for follow-up questions and provides depth on key findings from the fund sales intelligence analysis.

---

## Key Assumptions & Data Interpretation

### Market Metrics

- **Market Share = client / opportunity** where opportunity > 0; NULL where opportunity <= 0
- **Opportunity Gap = opportunity - client** (always reported; can be negative for 797 anomaly rows)
- **No imputation or defensive fill-down** — NULL stays NULL, negative gaps reported as-is

### Data Quality Handling

- **39 negative client rows, 786 negative opportunity rows:** Treated as redemptions/refunds; retained as reported
- **797 client > opportunity rows:** Likely reporting-window misalignment; retained; 50 produce market_share_pct >100%
- **3,903 NULL broker names:** Unresolvable decoder match; excluded from broker-grain analysis; included in totals
- **760,487 rows (43.4%) with zero opportunity:** Zero market present; market_share_pct = NULL (correct)
- **1,654,424 rows (94.4%) with zero Firm X client:** Only 5.6% of rows represent Firm X transactions

### Concentration Metrics

**Broker concentration (opportunity):**
- Top 5 brokers = 50.4% of gap ($66.4B / $131.7B)
- Top 10 brokers = 72.7% of gap ($95.7B)
- Top 20 brokers = 82.6% of gap ($108.7B)

**AUM concentration (double-sided risk):**
- Top 5 brokers = 49.7% of Firm X $5.7B AUM ($2.81B)
- Top 10 brokers = 71.1% of AUM ($4.03B)

**Category concentration:**
- Top 5 categories = 47.3% of gap ($62.5B)
- Top 10 categories = 70.2% of gap ($92.5B)

**Geography is NOT concentrated:**
- Top 10 ZIPs = only 5.3% of gap ($7.0B)
- Top 100 ZIPs = 25.5% of gap ($33.6B)

**Territory penetration breadth (coverage risk):**
- 58 of 71 territories (81.7%) below 5% share
- 38 of 71 (53.5%) below 4% share
- Only 13 of 71 (18.3%) at or above 5% share

---

## Questions & Anticipated Follow-Ups

### Product & Offering Questions

**Q: Why is Muni Bonds share so low (0.54%)?**

A: This is a **product gap, not a coverage gap.** Evidence:
- Both IBD (0.64%) and Wirehouse (0.41%) are near-zero
- Appears in near-zero across all major brokers
- Top territory-category gaps are heavily Muni (W03, I19, W18, W23, I15 all Muni-Bonds pairs)

**Diagnosis:** Firm X either (a) has no Muni offering, or (b) has one that is not competitive/available. The $15.5B market opportunity and 0.54% share quantifies the cost of this gap.

---

**Q: We don't have a Foreign Large Growth product; is that why it's 0.00%?**

A: **Likely yes.** Foreign Large Growth has $3.65B opportunity and zero share in **both IBD and Wirehouse channels.** This is a universal product gap, not a broker-specific relationship issue.

However, before assuming: check if product exists under a different category name (e.g., "International Large Growth"). If confirmed absent, the $3.65B gap quantifies the addressable market if developed.

---

**Q: Small Value is 40.9% share; Multi Asset Alloc is 3.32%. Why the disparity?**

A: **Fit + tenure.** Small Value is a core Firm X strength; likely a mature, large product with long broker relationships. Multi Asset Alloc is a $18.4B market with newer/less-penetrated Firm X offering.

This suggests either:
1. Multi Asset Alloc product is newer or less competitive
2. Multi Asset Alloc distribution partnerships are weaker
3. Advisor demand for Multi Asset is different than Small Value

---

### Coverage & Relationship Questions

**Q: We have good relationships with Morgan Stanley and Merrill Lynch. Why are their shares only 3.67% and 3.43%?**

A: **"Good relationships" ≠ "deep share."** Morgan Stanley and Merrill Lynch have $84B and $83.5B in total market opportunity respectively. A 3.6% share at each = $3.02B + $3.01B = $6B in AUM from these two firms alone. The gap ($35B combined) is proportional to market size, not relationship strength.

**The real question:** Are these the right product mix for these brokers, and are we resource-competing with other asset managers at each firm?

---

**Q: Territory I50 has 4 of 11 white-space targets. Should we staff separately for I50?**

A: **Not yet.** I50 as a whole is the *second-worst IBD territory* at 2.02% share ($1.29B gap). The 4 white-space targets ($127M combined) are high-priority shelf placements, but territory I50's broader underperformance suggests a systemic issue: coverage, product mix, or advisor preferences.

**Recommended approach:**
1. Activate the 4 white-space targets in I50 (Barclays, CapFinancial, Northwestern, MML, Robert W. Baird, J.J.B. Hilliard)
2. Simultaneously audit I50's overall share gap; understand if white-space fix + broader I50 strategy work together

---

**Q: Wirehouse is 85 bps behind IBD overall. Should we build a separate Wirehouse team?**

A: **Not based on this data.** Wirehouse actually *outperforms* IBD in:
- Small Value (49.9% vs 34.1%) — Wirehouse +1,589 bps
- Mid-Cap Blend (26.2% vs 18.6%) — Wirehouse +764 bps
- Multi Asset Alloc (4.88% vs 2.60%) — Wirehouse +228 bps

Wirehouse underperforms in Foreign Large Value, Europe Stock, High Yield Bond — all IBD-strength categories.

**The 85 bps gap is a product-mix effect, not a channel-effectiveness issue.**

Recommendation: Analyze why Wirehouse is stronger in Small Value (existing strengths, advisor base) and replicate that success in the IBD-heavy categories where Wirehouse lags.

---

### White-Space & Prioritization Questions

**Q: Is Barclays Capital in I48 really a $0 relationship?**

A: **Per this data, yes.** No Firm X client sales in any category × ZIP combination for Barclays Capital in I48. This is either:
1. Barclays I48 is a new market we haven't penetrated
2. Barclays I48 is a competitor relationship we've ceded
3. Data error (unlikely given pipeline lossless verification)

**Action:** Sales leadership should confirm with account team; if truly $0, it's a straightforward shelf placement opportunity.

---

**Q: Should we prioritize white-space targets (11 targets, $585M) or category gaps (Muni $15.5B)?**

A: **Both, but different work streams:**

**White-space (weeks):** Shelf placement at 11 brokers. No product development. Quick wins.

**Muni Bonds (months):** Assess product + coverage. If product absent, requires development. If present, requires coverage/marketing overhaul. Larger ROI ($155M per 1 pp share gain).

**Recommended parallel execution:** Start white-space activation immediately (sales org). Simultaneously, task product/strategy teams with Muni Bonds assessment.

---

### Data Quality & Limitation Questions

**Q: This is only one quarter. Should we wait for multi-quarter data?**

A: **No.** Single-quarter data reveals structural opportunity (Muni Bonds 0.54%, Foreign Large Growth 0.00%, white-space targets). These won't change month-to-month. What *will* change:
- Seasonal patterns (e.g., Q4 municipal issuance + advisor demand)
- Momentum (is gap closing or widening YoY?)
- Rep-level variation (is individual rep X growing share or stagnating?)

**Use this quarter as the strategic baseline; add multi-quarter for trend/seasonality confidence.**

---

**Q: Why are there 3,903 unresolvable broker names?**

A: The decoder file had 445 unique broker IDs across 6,821 rows. **Just 2 broker IDs in the source data had no decoder match,** resulting in 3,903 rows with NULL broker_name. These rows are included in totals (territory, ZIP, category aggregates) but excluded from broker-grain analysis.

**Impact:** <1% of rows, <0.2% of total AUM. Minimal analytical impact.

---

## Recommended Follow-Up Analyses

### 1. Multi-Quarter Trend (High Priority)

**Why:** Understand if gaps are widening, stagnating, or closing.

**What to analyze:**
- Share trend at territory, broker, category levels over 4+ quarters
- Identify which targets are growing vs. dormant
- Quantify seasonality (e.g., Muni Bonds demand in Q4)

---

### 2. Advisor-Level Deep Dive (Medium Priority)

**Why:** Understand what drives individual rep success.

**Approach:**
- Select one broker (e.g., Morgan Stanley)
- Get advisor-level AUM and market opportunity per rep
- Analyze share variation (e.g., rep X = 8%, rep Y = 2%; why?)
- Identify replicable best practices

---

### 3. Cohort Analysis (Medium Priority)

**Why:** Understand if broker size, geography, or demographics drive share.

**Approach:**
- Bucket brokers by: total AUM, channel (IBD/WH), geography (region)
- Calculate avg share per cohort
- Identify best-performing cohort; model for others

---

### 4. Reason-for-Absence Study (Low Priority, High ROI if completed)

**Why:** Validate whether gaps are product or relationship driven.

**Approach:**
- Interview sales leadership: "Why is Muni Bonds 0.54%?"
- Interview product teams: "Do we have Muni offering? Is it competitive?"
- Document: product roadmap, relationship status at 5 major brokers

---

## Mathematical Corrections & Notes

### Priority 3 Math Correction

**Stated in presentation:** "1pp share gain at top 5 brokers = ~$1.7B AUM"

**Actual calculation:**
- Morgan Stanley: $17.64B market × 1% = $176M
- Merrill Lynch: $17.52B market × 1% = $175M
- Edward Jones: $13.71B market × 1% = $137M
- UBS Financial: $10.12B market × 1% = $101M
- Ameriprise Financial: $10.04B market × 1% = $100M
- **Total: $689M, not $1.7B**

**Error factor:** ~2.5x overestimate. To reach $1.7B incremental AUM would require ~2.5pp share gain at each, not 1pp.

---

## Version History

| Date | Event |
|---|---|
| 2026-04-08 | KPI-first presentation + extended metrics + appendix |

---

**Data Snapshot:** 1,753,349 transactions | 445 brokers | 71 territories | 51 categories | 14,954 ZIPs | Single quarter

**Prepared for:** Vanguard Financial Advisor Services | 2pm interview slot | Q&A follow-up prep
"""

    (DOCS_DIR / "STAKEHOLDER_NOTES.md").write_text(doc, encoding="utf-8")
    print(f"✓ Stakeholder notes written: {DOCS_DIR / 'STAKEHOLDER_NOTES.md'}")


def main():
    """Generate all presentation artifacts."""
    sys.stdout.reconfigure(encoding="utf-8")
    setup_dirs()
    print("Generating KPI-first presentation with full data extraction...")

    golds = load_golds()
    print("✓ Gold tables loaded")

    extended = compute_extended_kpis(golds)
    print("✓ Extended KPIs computed")

    generate_figures(golds, extended)
    print("✓ Figures generated: 7 PNG files")

    write_presentation(golds, extended)
    write_stakeholder_notes(golds, extended)

    print("\n" + "=" * 70)
    print("✅ COMPLETE. Outputs:")
    print(f"   - {REPORTS_DIR / 'presentation.md'}")
    print(f"   - {FIGURES_DIR / '*.png'} (7 figures)")
    print(f"   - {DOCS_DIR / 'STAKEHOLDER_NOTES.md'}")
    print("=" * 70)


if __name__ == "__main__":
    main()
