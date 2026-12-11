"""rs-FSHESI Sumatra monitoring dashboard (Streamlit).

Run:  streamlit run app.py
Data: data/rs_fshesi_panel.csv (10 provinces x 2020-2024) and
      data/sumatra_provinces.geojson (ADM1 boundaries).
"""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

HERE = Path(__file__).parent
st.set_page_config(page_title="rs-FSHESI Sumatra Monitor", page_icon="🌾", layout="wide")

NAMES = {
    "ACEH": "Aceh", "SUMATERA UTARA": "North Sumatra", "SUMATERA BARAT": "West Sumatra",
    "RIAU": "Riau", "KEPULAUAN RIAU": "Riau Islands", "JAMBI": "Jambi",
    "SUMATERA SELATAN": "South Sumatra", "BENGKULU": "Bengkulu", "LAMPUNG": "Lampung",
    "KEPULAUAN BANGKA BELITUNG": "Bangka Belitung",
}

# indicator key -> (label, unit, higher_is_better, colour scale)
INDICATORS = {
    "Composite index": {
        "rsFSHESI": ("rs-FSHESI score", "score", True, "RdYlGn"),
    },
    "Food security": {
        "pou": ("Prevalence of undernourishment (PoU)", "%", False, "OrRd"),
        "fies": ("Moderate or severe food insecurity (FIES)", "%", False, "PuRd"),
        "poverty": ("Poverty rate", "%", False, "Reds"),
        "crop": ("Food crop productivity", "quintal/ha", True, "YlGn"),
        "water": ("Access to safe drinking water", "%", True, "Blues"),
        "price": ("Average commodity price", "IDR", False, "Oranges"),
    },
    "Environment (satellite)": {
        "ghg": ("Greenhouse Gas Emission Index (TROPOMI)", "0-100", False, "YlOrBr"),
        "ndvi": ("NDVI, MODIS (x10^4)", "index", True, "Greens"),
        "rain": ("Annual rainfall, CHIRPS", "mm/year", True, "PuBu"),
    },
    "Human resources": {
        "ntp": ("Farmer's exchange rate (NTP)", "index", True, "Teal"),
        "labor": ("Labor force in agriculture", "%", False, "Purples"),
    },
}
DIMENSIONS = ["Food Availability", "Food Accessibility", "Food Utilization", "Food Stability",
              "Employment", "Ecosystem Health", "Climate"]

CSS = """
<style>
.block-container {padding-top: 1.4rem; padding-bottom: 1rem;}
.hero {background: linear-gradient(120deg,#1f4e5f 0%,#2e7d6b 100%); color:#fff; border-radius:16px;
       padding:20px 26px; margin-bottom:14px;}
.hero h1 {font-size:1.7rem; margin:0; color:#fff;}
.hero p {margin:4px 0 0 0; opacity:.85; font-size:.95rem;}
.kpi {background:#fff; border:1px solid #e3e8eb; border-radius:14px; padding:14px 16px;}
.kpi .l {font-size:.78rem; color:#5d6b73; text-transform:uppercase; letter-spacing:.05em;}
.kpi .v {font-size:1.55rem; font-weight:700; color:#1f2d33; line-height:1.25;}
.kpi .s {font-size:.8rem; color:#5d6b73;}
section[data-testid="stSidebar"] {background:#f4f7f8;}
header[data-testid="stHeader"] {display:none;}
</style>
"""


@st.cache_data
def load():
    df = pd.read_csv(HERE / "data" / "rs_fshesi_panel.csv")
    df["Province"] = df["Provinsi"].map(NAMES)
    geo = json.loads((HERE / "data" / "sumatra_provinces.geojson").read_text())
    return df, geo


def kpi(col, label, value, sub=""):
    col.markdown(f'<div class="kpi"><div class="l">{label}</div><div class="v">{value}</div>'
                 f'<div class="s">{sub}</div></div>', unsafe_allow_html=True)


def choropleth(df, geo, key, label, unit, scale, better):
    fig = px.choropleth(df, geojson=geo, locations="Provinsi", featureidkey="properties.ADM1_EN",
                        color=key, hover_name="Province", color_continuous_scale=scale,
                        labels={key: f"{label} ({unit})"})
    fig.update_geos(visible=False, projection_type="mercator", lonaxis_range=[94.6, 108.9], lataxis_range=[-6.4, 6.3])
    fig.update_traces(marker_line_color="white", marker_line_width=0.8)
    fig.update_layout(height=430, margin=dict(l=0, r=0, t=6, b=0),
                      coloraxis_colorbar=dict(title=unit, thickness=12, len=0.75))
    return fig


def bar(df, key, unit, scale, better):
    d = df.sort_values(key, ascending=not better)
    fig = px.bar(d, x=key, y="Province", orientation="h", color=key, color_continuous_scale=scale,
                 labels={key: unit, "Province": ""})
    fig.update_layout(height=430, margin=dict(l=0, r=10, t=6, b=0), coloraxis_showscale=False,
                      yaxis=dict(categoryorder="array", categoryarray=list(d["Province"])[::-1]),
                      plot_bgcolor="white")
    fig.update_xaxes(gridcolor="#eef1f3")
    return fig


def main():
    st.markdown(CSS, unsafe_allow_html=True)
    df, geo = load()
    years = sorted(df["Tahun"].unique())

    with st.sidebar:
        st.markdown("### Dashboard settings")
        category = st.selectbox("Monitoring category", list(INDICATORS) + ["Temporal analysis"])
        year = st.select_slider("Year", options=years, value=years[-1])
        if category != "Temporal analysis":
            opts = INDICATORS[category]
            key = st.selectbox("Indicator", list(opts), format_func=lambda k: opts[k][0])
        st.caption("Data: BPS-Statistics Indonesia, Google Earth Engine (MODIS, CHIRPS, Sentinel-5P), HDX. "
                   "Index: two-stage, direction-corrected BoD-DEA.")

    st.markdown('<div class="hero"><h1>🌾 Sumatra Food Security &amp; Sustainability Monitor</h1>'
                '<p>Remotely sensed Food Security, Human Resource and Environmental Sustainability Index '
                '(rs-FSHESI) · 10 provinces · 2020–2024</p></div>', unsafe_allow_html=True)

    if category == "Temporal analysis":
        temporal(df)
        return

    label, unit, better, scale = INDICATORS[category][key]
    cur = df[df["Tahun"] == year]
    prev = df[df["Tahun"] == year - 1] if year - 1 in years else None
    mean_now = cur[key].mean()
    best = cur.loc[cur[key].idxmax() if better else cur[key].idxmin()]
    worst = cur.loc[cur[key].idxmin() if better else cur[key].idxmax()]
    fmt = (lambda v: f"{v:,.3f}") if key == "rsFSHESI" else (lambda v: f"{v:,.2f}" if abs(v) < 1000 else f"{v:,.0f}")
    delta = ""
    if prev is not None:
        dv = mean_now - prev[key].mean()
        delta = f"{'▲' if dv > 0 else '▼'} {fmt(abs(dv))} vs {year - 1}"

    c1, c2, c3, c4 = st.columns(4)
    kpi(c1, f"Sumatra mean, {year}", fmt(mean_now), delta)
    kpi(c2, "Best performing", best["Province"], fmt(best[key]))
    kpi(c3, "Needs attention", worst["Province"], fmt(worst[key]))
    kpi(c4, "Spread (max − min)", fmt(cur[key].max() - cur[key].min()), unit)

    st.markdown(f"#### {label} · {year}")
    left, right = st.columns([1.15, 1])
    left.plotly_chart(choropleth(cur, geo, key, label, unit, scale, better), use_container_width=True)
    right.plotly_chart(bar(cur, key, unit, scale, better), use_container_width=True)

    if key == "rsFSHESI":
        st.markdown("#### Dimension profile")
        prof = cur.set_index("Province")[DIMENSIONS].round(3)
        st.dataframe(prof.style.format("{:.3f}").background_gradient(cmap="RdYlGn", vmin=0, vmax=1), use_container_width=True)


def temporal(df):
    opts = {k: v for cat in INDICATORS.values() for k, v in cat.items()}
    c1, c2 = st.columns([1, 2])
    key = c1.selectbox("Indicator", list(opts), format_func=lambda k: opts[k][0])
    provs = c2.multiselect("Provinces", sorted(df["Province"].unique()),
                           default=sorted(df["Province"].unique()))
    label, unit, better, _ = opts[key]
    d = df[df["Province"].isin(provs)]
    fig = px.line(d, x="Tahun", y=key, color="Province", markers=True,
                  labels={"Tahun": "Year", key: f"{label} ({unit})"})
    mean = df.groupby("Tahun")[key].mean()
    fig.add_trace(go.Scatter(x=mean.index, y=mean.values, name="Sumatra mean", mode="lines",
                             line=dict(color="black", dash="dash", width=2)))
    fig.update_layout(height=470, plot_bgcolor="white", margin=dict(l=0, r=0, t=10, b=0),
                      xaxis=dict(dtick=1), legend=dict(title=""))
    fig.update_yaxes(gridcolor="#eef1f3")
    st.markdown(f"#### {label}, 2020–2024")
    st.plotly_chart(fig, use_container_width=True)
    first, last = df[df.Tahun == df.Tahun.min()].set_index("Province")[key], df[df.Tahun == df.Tahun.max()].set_index("Province")[key]
    chg = (last - first).sort_values(ascending=not better).rename("Change 2020→2024").to_frame()
    st.markdown("#### Change over the period")
    st.dataframe(chg.style.format("{:,.3f}"), use_container_width=True)


if __name__ == "__main__":
    main()
