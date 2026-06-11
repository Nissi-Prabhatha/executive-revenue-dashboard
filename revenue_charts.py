"""
python/viz/revenue_charts.py
──────────────────────────────
Generates interactive Plotly charts from the revenue mart.
Run standalone or call from a Streamlit/Jupyter notebook.

Charts generated:
  1. Monthly revenue trend with MoM % overlay
  2. Top 10 artists bar chart
  3. Territory heat map (choropleth)
  4. Stream type revenue mix (donut)
  5. Revenue tier distribution

Run:
    python -m python.viz.revenue_charts
    # Opens all charts in browser and exports to docs/
"""

import logging
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

EXPORT_DIR = Path("data/exports")
DOCS_DIR   = Path("docs")
DOCS_DIR.mkdir(exist_ok=True)

COLORS = {
    "blue":   "#3b82f6",
    "purple": "#a78bfa",
    "teal":   "#2dd4bf",
    "amber":  "#f59e0b",
    "green":  "#22c55e",
    "bg":     "#0f172a",
    "card":   "#1e293b",
    "text":   "#f1f5f9",
    "muted":  "#94a3b8",
}

TEMPLATE = "plotly_dark"


# ── Load data ─────────────────────────────────────────────────────────────────

def load_snapshot(name: str = "revenue_summary") -> pd.DataFrame:
    """Load most recent CSV export for given snapshot name."""
    csvs = sorted(EXPORT_DIR.glob(f"{name}_*.csv"))
    if not csvs:
        raise FileNotFoundError(
            f"No {name} snapshot found. Run python/etl/pipeline.py first."
        )
    df = pd.read_csv(csvs[-1], parse_dates=["transaction_month"])
    log.info(f"Loaded {len(df):,} rows from {csvs[-1].name}")
    return df


# ── Charts ────────────────────────────────────────────────────────────────────

def chart_monthly_trend(df: pd.DataFrame) -> go.Figure:
    """Line chart: monthly revenue + MoM % bars."""
    monthly = (
        df.groupby("transaction_month", as_index=False)
        .agg(
            revenue=("gross_revenue_usd", "sum"),
            streams=("total_streams", "sum"),
            mom_pct=("mom_revenue_pct", "mean"),
        )
        .sort_values("transaction_month")
    )

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=monthly["transaction_month"],
            y=monthly["mom_pct"],
            name="MoM Growth %",
            marker_color=[COLORS["green"] if v >= 0 else COLORS["amber"]
                          for v in monthly["mom_pct"]],
            opacity=0.5,
        ),
        secondary_y=True,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly["transaction_month"],
            y=monthly["revenue"],
            name="Gross Revenue",
            line=dict(color=COLORS["blue"], width=2.5),
            mode="lines+markers",
        ),
        secondary_y=False,
    )
    fig.update_layout(
        title="Monthly Revenue Trend with MoM Growth",
        template=TEMPLATE,
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    fig.update_yaxes(title_text="Gross Revenue (USD)", secondary_y=False)
    fig.update_yaxes(title_text="MoM Growth %", secondary_y=True)
    return fig


def chart_top_artists(df: pd.DataFrame, n: int = 10) -> go.Figure:
    """Horizontal bar: top N artists by total revenue."""
    top = (
        df.groupby("artist_name", as_index=False)["gross_revenue_usd"]
        .sum()
        .nlargest(n, "gross_revenue_usd")
        .sort_values("gross_revenue_usd")
    )
    fig = px.bar(
        top,
        x="gross_revenue_usd",
        y="artist_name",
        orientation="h",
        title=f"Top {n} Artists by Revenue",
        labels={"gross_revenue_usd": "Gross Revenue (USD)", "artist_name": "Artist"},
        color="gross_revenue_usd",
        color_continuous_scale=[[0, COLORS["purple"]], [1, COLORS["blue"]]],
        template=TEMPLATE,
    )
    fig.update_layout(showlegend=False, coloraxis_showscale=False)
    return fig


def chart_territory(df: pd.DataFrame) -> go.Figure:
    """Choropleth: revenue by territory/country."""
    geo = (
        df.groupby("territory", as_index=False)["gross_revenue_usd"]
        .sum()
    )
    fig = px.choropleth(
        geo,
        locations="territory",
        locationmode="country names",
        color="gross_revenue_usd",
        title="Revenue by Territory",
        color_continuous_scale=px.colors.sequential.Blues,
        template=TEMPLATE,
    )
    return fig


def chart_stream_mix(df: pd.DataFrame) -> go.Figure:
    """Donut chart: revenue by stream type (PAID / FREE / RADIO)."""
    mix = df.groupby("stream_type", as_index=False)["gross_revenue_usd"].sum()
    fig = px.pie(
        mix,
        names="stream_type",
        values="gross_revenue_usd",
        title="Revenue Mix by Stream Type",
        hole=0.55,
        color_discrete_sequence=[COLORS["blue"], COLORS["teal"], COLORS["purple"]],
        template=TEMPLATE,
    )
    return fig


def chart_revenue_tiers(df: pd.DataFrame) -> go.Figure:
    """Stacked bar: revenue tier distribution by month."""
    tier_order = ["PLATINUM", "GOLD", "SILVER", "BRONZE"]
    monthly_tier = (
        df.groupby(["transaction_month", "revenue_tier"], as_index=False)
        ["gross_revenue_usd"].sum()
    )
    fig = px.bar(
        monthly_tier,
        x="transaction_month",
        y="gross_revenue_usd",
        color="revenue_tier",
        title="Revenue Distribution by Tier (Monthly)",
        category_orders={"revenue_tier": tier_order},
        color_discrete_map={
            "PLATINUM": COLORS["blue"],
            "GOLD":     COLORS["amber"],
            "SILVER":   COLORS["muted"],
            "BRONZE":   COLORS["teal"],
        },
        template=TEMPLATE,
    )
    return fig


# ── Main ──────────────────────────────────────────────────────────────────────

def generate_all() -> None:
    df = load_snapshot("revenue_summary")

    charts = {
        "monthly_trend":    chart_monthly_trend(df),
        "top_artists":      chart_top_artists(df),
        "territory_map":    chart_territory(df),
        "stream_mix":       chart_stream_mix(df),
        "revenue_tiers":    chart_revenue_tiers(df),
    }

    for name, fig in charts.items():
        out = DOCS_DIR / f"{name}.html"
        fig.write_html(str(out), include_plotlyjs="cdn")
        log.info(f"Saved → {out}")
        fig.show()

    log.info(f"All {len(charts)} charts generated in docs/")


if __name__ == "__main__":
    generate_all()
