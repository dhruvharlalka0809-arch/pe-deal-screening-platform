from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class DealWeights:
    growth: float = 0.13
    margin: float = 0.12
    cash_quality: float = 0.13
    recurring_revenue: float = 0.10
    leverage_capacity: float = 0.12
    entry_valuation: float = 0.10
    sector_attractiveness: float = 0.12
    management: float = 0.08
    synergy: float = 0.05
    risk: float = 0.05


REQUIRED_COLUMNS = {
    "Target",
    "Sector",
    "Revenue",
    "Revenue_Growth",
    "EBITDA_Margin",
    "FCF_Conversion",
    "Recurring_Revenue",
    "Net_Debt_EBITDA",
    "Customer_Concentration",
    "Entry_EV_EBITDA",
    "Sector_Growth",
    "Fragmentation",
    "Management_Score",
    "Synergy_Potential",
    "Integration_Risk",
}


def load_targets(path: str) -> pd.DataFrame:
    return pd.read_csv(path)


def normalize_targets(df: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED_COLUMNS.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    output = df.copy()
    numeric_columns = REQUIRED_COLUMNS.difference({"Target", "Sector"})
    for column in numeric_columns:
        output[column] = pd.to_numeric(output[column], errors="coerce")
    return output.dropna(subset=["Target", "Revenue"]).reset_index(drop=True)


def score_targets(df: pd.DataFrame, weights: DealWeights) -> pd.DataFrame:
    targets = normalize_targets(df)
    output = targets.copy()
    output["Growth_Score"] = score_positive(output["Revenue_Growth"], 0.03, 0.22)
    output["Margin_Score"] = score_positive(output["EBITDA_Margin"], 0.10, 0.25)
    output["Cash_Quality_Score"] = score_positive(output["FCF_Conversion"], 0.40, 0.85)
    output["Recurring_Revenue_Score"] = score_positive(output["Recurring_Revenue"], 0.35, 0.90)
    output["Leverage_Capacity_Score"] = score_negative(output["Net_Debt_EBITDA"], 0.0, 3.5)
    output["Entry_Valuation_Score"] = score_negative(output["Entry_EV_EBITDA"], 7.0, 14.5)
    output["Sector_Attractiveness_Score"] = (
        score_positive(output["Sector_Growth"], 0.03, 0.16) * 0.60
        + score_positive(output["Fragmentation"], 0.40, 0.80) * 0.40
    )
    output["Management_Score_Normalized"] = score_positive(output["Management_Score"], 1.0, 10.0)
    output["Synergy_Score"] = score_positive(output["Synergy_Potential"], 0.08, 0.30)
    output["Risk_Score"] = (
        score_negative(output["Customer_Concentration"], 0.10, 0.40) * 0.45
        + score_negative(output["Integration_Risk"], 0.15, 0.45) * 0.55
    )
    output["Deal_Score"] = (
        output["Growth_Score"] * weights.growth
        + output["Margin_Score"] * weights.margin
        + output["Cash_Quality_Score"] * weights.cash_quality
        + output["Recurring_Revenue_Score"] * weights.recurring_revenue
        + output["Leverage_Capacity_Score"] * weights.leverage_capacity
        + output["Entry_Valuation_Score"] * weights.entry_valuation
        + output["Sector_Attractiveness_Score"] * weights.sector_attractiveness
        + output["Management_Score_Normalized"] * weights.management
        + output["Synergy_Score"] * weights.synergy
        + output["Risk_Score"] * weights.risk
    )
    output["Enterprise_Value"] = output["Revenue"] * output["EBITDA_Margin"] * output["Entry_EV_EBITDA"]
    output["Debt_Capacity"] = output["Revenue"] * output["EBITDA_Margin"] * 3.5
    output["Estimated_Equity_Check"] = (output["Enterprise_Value"] - output["Debt_Capacity"]).clip(lower=0)
    output["Diligence_Flags"] = output.apply(build_diligence_flags, axis=1)
    output["Priority"] = output.apply(classify_priority, axis=1)
    return output.sort_values("Deal_Score", ascending=False).reset_index(drop=True)


def build_sector_summary(scored: pd.DataFrame) -> pd.DataFrame:
    summary = scored.groupby("Sector", as_index=False).agg(
        Targets=("Target", "count"),
        Avg_Deal_Score=("Deal_Score", "mean"),
        Avg_Growth=("Revenue_Growth", "mean"),
        Avg_Margin=("EBITDA_Margin", "mean"),
        Avg_Entry_Multiple=("Entry_EV_EBITDA", "mean"),
        Avg_Risk_Score=("Risk_Score", "mean"),
    )
    return summary.sort_values("Avg_Deal_Score", ascending=False).reset_index(drop=True)


def build_ic_memo(scored: pd.DataFrame) -> str:
    top = scored.iloc[0]
    top_three_lines = "\n".join(
        f"- **{row.Target}:** {float(row.Deal_Score):.1f}/100, {row.Priority}, {row.Diligence_Flags}"
        for row in scored.head(3).itertuples()
    )
    priority_counts = scored["Priority"].value_counts()
    high_priority = int(priority_counts.get("High priority", 0))
    watchlist = int(priority_counts.get("Watchlist", 0))
    passed = int(priority_counts.get("Pass", 0))
    sector_summary = build_sector_summary(scored)
    best_sector = sector_summary.iloc[0]
    common_flags = most_common_flags(scored)
    flags = top.Diligence_Flags
    return f"""### PE Deal Screening IC Memo

**Top target:** {top.Target}

**Priority:** {top.Priority}

**Deal score:** {float(top.Deal_Score):.1f}/100

**Investment thesis:** {top.Target} screens well because it combines {float(top.Revenue_Growth):.1%} revenue growth, {float(top.EBITDA_Margin):.1%} EBITDA margin, {float(top.FCF_Conversion):.1%} FCF conversion, {float(top.Recurring_Revenue):.1%} recurring revenue, and a {float(top.Entry_EV_EBITDA):.1f}x entry multiple.

**Capital structure readout:** Estimated debt capacity is {format_money(float(top.Debt_Capacity))}; estimated equity check at the modeled entry multiple is {format_money(float(top.Estimated_Equity_Check))}.

**Top 3 targets:**
{top_three_lines}

**Pipeline summary:** {high_priority} high-priority targets, {watchlist} watchlist targets, and {passed} pass candidates.

**Best sector flow:** {best_sector.Sector} has the highest average deal score at {float(best_sector.Avg_Deal_Score):.1f}/100.

**Common diligence flags:** {common_flags}

**Diligence focus:** {flags}

**IC recommendation:** Advance to confirmatory diligence if commercial references validate retention quality, pricing power, and the assumed leverage capacity.
"""


def classify_priority(row: pd.Series) -> str:
    score = float(row["Deal_Score"])
    flags = count_flags(str(row["Diligence_Flags"]))
    if score >= 72 and flags <= 1:
        return "High priority"
    if score < 48 or flags >= 3:
        return "Pass"
    return "Watchlist"


def build_diligence_flags(row: pd.Series) -> str:
    flags = []
    if float(row["Entry_EV_EBITDA"]) > 13.0:
        flags.append("High entry multiple")
    if float(row["Net_Debt_EBITDA"]) > 2.5:
        flags.append("Limited leverage capacity")
    if float(row["Customer_Concentration"]) > 0.30:
        flags.append("Customer concentration")
    if float(row["FCF_Conversion"]) < 0.55:
        flags.append("Weak cash conversion")
    if float(row["Integration_Risk"]) > 0.35:
        flags.append("Integration risk")
    return ", ".join(flags) if flags else "None"


def count_flags(flags: str) -> int:
    if flags == "None":
        return 0
    return len([flag for flag in flags.split(",") if flag.strip()])


def most_common_flags(scored: pd.DataFrame) -> str:
    counts: dict[str, int] = {}
    for flags in scored["Diligence_Flags"]:
        if flags == "None":
            continue
        for flag in str(flags).split(","):
            clean_flag = flag.strip()
            if clean_flag:
                counts[clean_flag] = counts.get(clean_flag, 0) + 1
    if not counts:
        return "None"
    ranked = sorted(counts.items(), key=lambda item: item[1], reverse=True)
    return ", ".join(f"{flag} ({count})" for flag, count in ranked[:3])


def score_positive(series: pd.Series, floor: float, ceiling: float) -> pd.Series:
    return ((series - floor) / (ceiling - floor) * 100).clip(lower=0, upper=100)


def score_negative(series: pd.Series, floor: float, ceiling: float) -> pd.Series:
    return (100 - ((series - floor) / (ceiling - floor) * 100)).clip(lower=0, upper=100)


def format_money(value: float) -> str:
    return f"${value:,.1f}M"
