"""Interactive ChainPulse dashboard."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st


DB_PATH = Path("data/processed/chainpulse.duckdb")


@st.cache_data(show_spinner=False)
def query(sql: str) -> pd.DataFrame:
    if not DB_PATH.exists():
        return pd.DataFrame()
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        return con.execute(sql).fetchdf()


st.set_page_config(page_title="ChainPulse", page_icon="CP", layout="wide")

st.title("ChainPulse")
st.caption("On-chain flow intelligence for protocol growth and data teams")

summary = query(
    """
    SELECT
        COUNT(*) AS transactions,
        COUNT(DISTINCT block_number) AS blocks,
        COUNT(DISTINCT from_address) AS active_senders,
        COUNT(DISTINCT to_address) AS active_receivers,
        ROUND(SUM(value_eth), 3) AS volume_eth,
        ROUND(AVG(gas_price_gwei), 2) AS avg_gas_price_gwei
    FROM fact_transactions
    """
)

if summary.empty:
    st.error("No warehouse found. Run `make demo` first.")
    st.stop()

row = summary.iloc[0]
cols = st.columns(5)
cols[0].metric("Transactions", f"{int(row.transactions):,}")
cols[1].metric("Blocks", f"{int(row.blocks):,}")
cols[2].metric("Active Senders", f"{int(row.active_senders):,}")
cols[3].metric("Volume ETH", f"{row.volume_eth:,.1f}")
cols[4].metric("Avg Gas", f"{row.avg_gas_price_gwei:,.1f} gwei")

daily = query(
    """
    SELECT block_date, watched_segment, tx_count, volume_eth, whale_tx_count
    FROM mart_daily_flow
    ORDER BY block_date, watched_segment
    """
)
flows = query(
    """
    SELECT block_timestamp, watched_label, watchlist_direction, counterparty,
           value_eth, gas_price_gwei, tx_hash
    FROM mart_watchlist_flow
    ORDER BY block_timestamp DESC
    LIMIT 100
    """
)
alerts = query(
    """
    SELECT block_timestamp, alert_type, watched_label, watchlist_direction,
           value_eth, reason, tx_hash
    FROM mart_alerts
    ORDER BY block_timestamp DESC
    LIMIT 50
    """
)
counterparties = query(
    """
    SELECT watched_label, watchlist_direction, counterparty, tx_count, volume_eth
    FROM mart_top_counterparties
    ORDER BY volume_eth DESC
    LIMIT 20
    """
)

tab_overview, tab_flows, tab_alerts = st.tabs(["Overview", "Flows", "Alerts"])

with tab_overview:
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Daily Watchlist Volume")
        chart_data = daily.pivot_table(
            index="block_date",
            columns="watched_segment",
            values="volume_eth",
            aggfunc="sum",
            fill_value=0,
        )
        st.line_chart(chart_data)
    with right:
        st.subheader("Top Counterparties")
        st.dataframe(counterparties, use_container_width=True, hide_index=True)

with tab_flows:
    st.subheader("Recent Watchlist Flows")
    st.dataframe(flows, use_container_width=True, hide_index=True)

with tab_alerts:
    st.subheader("Signal Queue")
    st.dataframe(alerts, use_container_width=True, hide_index=True)

