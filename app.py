import pandas as pd
import streamlit as st

from src.deal_model import (
    DealWeights,
    build_ic_memo,
    build_sector_summary,
    format_money,
    load_targets,
    score_targets,
)


def format_percent_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    output = df.copy()
    for column in columns:
        if column in output.columns:
            output[column] = output[column].map(lambda value: f"{value:.1%}")
    return output


def format_number_columns(df: pd.DataFrame, columns: list[str], suffix: str = "") -> pd.DataFrame:
    output = df.copy()
    for column in columns:
        if column in output.columns:
            output[column] = output[column].map(lambda value: f"{value:,.1f}{suffix}")
    return output


st.set_page_config(
    page_title="PE Deal Screening Platform",
    page_icon=":briefcase:",
    layout="wide",
)


@st.cache_data
def load_sample_targets() -> pd.DataFrame:
    return load_targets("data/target_universe.csv")


st.title("PE Deal Screening & Target Prioritization Platform")
st.caption("Rank acquisition targets by operating quality, sector attractiveness, valuation pressure, leverage capacity, and diligence risk.")

with st.sidebar:
    st.header("Deal Scoring Weights")
    uploaded_file = st.file_uploader("Upload target universe", type="csv")
    active_targets = pd.read_csv(uploaded_file) if uploaded_file else load_sample_targets()
    sector_filter = st.multiselect("Sector filter", sorted(active_targets["Sector"].dropna().unique()))
    st.caption("No sectors selected = all sectors shown.")
    growth = st.slider("Growth", 0.00, 0.25, 0.13, 0.01)
    margin = st.slider("EBITDA margin", 0.00, 0.25, 0.12, 0.01)
    cash_quality = st.slider("Cash quality", 0.00, 0.25, 0.13, 0.01)
    recurring_revenue = st.slider("Recurring revenue", 0.00, 0.20, 0.10, 0.01)
    leverage_capacity = st.slider("Leverage capacity", 0.00, 0.25, 0.12, 0.01)
    entry_valuation = st.slider("Entry valuation discipline", 0.00, 0.25, 0.10, 0.01)
    sector_attractiveness = st.slider("Sector attractiveness", 0.00, 0.25, 0.12, 0.01)
    management = st.slider("Management quality", 0.00, 0.20, 0.08, 0.01)
    synergy = st.slider("Synergy potential", 0.00, 0.15, 0.05, 0.01)
    risk = st.slider("Risk controls", 0.00, 0.15, 0.05, 0.01)

raw_weights = {
    "growth": growth,
    "margin": margin,
    "cash_quality": cash_quality,
    "recurring_revenue": recurring_revenue,
    "leverage_capacity": leverage_capacity,
    "entry_valuation": entry_valuation,
    "sector_attractiveness": sector_attractiveness,
    "management": management,
    "synergy": synergy,
    "risk": risk,
}
total_weight = sum(raw_weights.values()) or 1.0
weights = DealWeights(**{key: value / total_weight for key, value in raw_weights.items()})

try:
    targets = active_targets.copy()
    if sector_filter:
        targets = targets.loc[targets["Sector"].isin(sector_filter)]
    if targets.empty:
        st.warning("No targets match the selected sector filter.")
        st.stop()
    scored = score_targets(targets, weights)
except Exception as exc:
    st.error(f"Could not score targets: {exc}")
    st.stop()

sector_summary = build_sector_summary(scored)
top = scored.iloc[0]
high_priority_count = int((scored["Priority"] == "High priority").sum())
watchlist_count = int((scored["Priority"] == "Watchlist").sum())
pass_count = int((scored["Priority"] == "Pass").sum())

hero = st.columns(5)
hero[0].metric("Top Target", str(top.Target))
hero[1].metric("Deal Score", f"{float(top.Deal_Score):.1f}/100")
hero[2].metric("High Priority", high_priority_count)
hero[3].metric("Watchlist", watchlist_count)
hero[4].metric("Pass", pass_count)

st.divider()

snapshot_tab, target_tab, sector_tab, capital_tab, memo_tab, data_tab = st.tabs(
    ["Deal Snapshot", "Target Ranking", "Sector View", "Capital Structure", "IC Memo", "Data"]
)

with snapshot_tab:
    left, right = st.columns([1.2, 1])
    with left:
        st.subheader("Deal Score Ranking")
        st.bar_chart(scored.set_index("Target")["Deal_Score"], use_container_width=True)
    with right:
        st.subheader("Top Target Readout")
        st.write(f"**{top.Target}** screens as **{top.Priority}**.")
        st.write(f"Entry valuation: **{float(top.Entry_EV_EBITDA):.1f}x EBITDA**")
        st.write(f"Enterprise value: **{format_money(float(top.Enterprise_Value))}**")
        st.write(f"Estimated equity check: **{format_money(float(top.Estimated_Equity_Check))}**")
        st.write(f"Diligence flags: **{top.Diligence_Flags}**")

    st.subheader("Priority Mix")
    priority_mix = scored["Priority"].value_counts().rename_axis("Priority").reset_index(name="Targets")
    st.bar_chart(priority_mix.set_index("Priority"), use_container_width=True)

with target_tab:
    st.subheader("Target Scorecard")
    display = scored[
        [
            "Target",
            "Sector",
            "Deal_Score",
            "Priority",
            "Revenue_Growth",
            "EBITDA_Margin",
            "FCF_Conversion",
            "Recurring_Revenue",
            "Net_Debt_EBITDA",
            "Entry_EV_EBITDA",
            "Diligence_Flags",
        ]
    ].copy()
    display = format_percent_columns(display, ["Revenue_Growth", "EBITDA_Margin", "FCF_Conversion", "Recurring_Revenue"])
    display = format_number_columns(display, ["Deal_Score"], "/100")
    display = format_number_columns(display, ["Net_Debt_EBITDA", "Entry_EV_EBITDA"], "x")
    st.dataframe(display, use_container_width=True, hide_index=True)

with sector_tab:
    st.subheader("Sector Attractiveness")
    sector_display = sector_summary.copy()
    sector_display = format_percent_columns(sector_display, ["Avg_Growth", "Avg_Margin"])
    sector_display = format_number_columns(sector_display, ["Avg_Deal_Score", "Avg_Risk_Score"], "/100")
    sector_display = format_number_columns(sector_display, ["Avg_Entry_Multiple"], "x")
    st.dataframe(sector_display, use_container_width=True, hide_index=True)
    st.bar_chart(sector_summary.set_index("Sector")["Avg_Deal_Score"], use_container_width=True)

with capital_tab:
    st.subheader("Debt Capacity vs Equity Check")
    capital = scored[["Target", "Enterprise_Value", "Debt_Capacity", "Estimated_Equity_Check"]].set_index("Target")
    st.bar_chart(capital, use_container_width=True)

with memo_tab:
    st.subheader("Investment Committee Target Memo")
    memo = build_ic_memo(scored)
    st.markdown(memo)
    st.download_button("Download memo", memo, "pe_deal_screening_ic_memo.md", "text/markdown")

with data_tab:
    st.subheader("Source Target Universe")
    st.dataframe(targets, use_container_width=True, hide_index=True)
    st.subheader("Scoring Methodology")
    st.write("Deal score uses fixed absolute thresholds for growth, margin, FCF conversion, recurring revenue, leverage, entry valuation, sector attractiveness, management quality, synergy potential, and risk controls.")
    st.write("Lower leverage, lower customer concentration, lower integration risk, and lower entry multiple score better.")
    st.write("Sector attractiveness is 60% sector growth and 40% fragmentation. This assumes a buy-and-build/platform strategy where fragmentation creates acquisition whitespace.")
    st.write("Risk score is 45% customer concentration and 55% integration risk.")
    st.write("Enterprise value equals EBITDA x entry multiple. Debt capacity equals EBITDA x 3.5x. Estimated equity check equals enterprise value less debt capacity, floored at zero.")
    st.write("Capital structure outputs are screening approximations, not full LBO outputs.")
