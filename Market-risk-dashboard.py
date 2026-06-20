import pandas as pd
import streamlit as st
from datetime import date

st.set_page_config(page_title="Market Risk Dashboard", layout="wide")

def get_fred_series(series_id):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    df = pd.read_csv(url)
    df.columns = ["date", series_id]
    df["date"] = pd.to_datetime(df["date"])
    df[series_id] = pd.to_numeric(df[series_id], errors="coerce")
    return df.dropna()

def latest_value(df, col):
    return df[col].dropna().iloc[-1]

def one_month_change(df, col):
    latest = df[col].dropna().iloc[-1]
    prev = df[col].dropna().iloc[-22]   # approx 1 trading month
    return latest - prev

def one_month_return(df, col):
    latest = df[col].dropna().iloc[-1]
    prev = df[col].dropna().iloc[-22]
    return (latest / prev - 1) * 100

# Pull data
spx = get_fred_series("SP500")
vix = get_fred_series("VIXCLS")
dgs2 = get_fred_series("DGS2")
dgs10 = get_fred_series("DGS10")
hy_oas = get_fred_series("BAMLH0A0HYM2")
wti = get_fred_series("DCOILWTICO")
fed = get_fred_series("DFF")
sofr = get_fred_series("SOFR")

# Calculate metrics
spx_1m = one_month_return(spx, "SP500")
vix_latest = latest_value(vix, "VIXCLS")

two_y = latest_value(dgs2, "DGS2")
ten_y = latest_value(dgs10, "DGS10")
curve_2s10s = (ten_y - two_y) * 100   # bps

hy_latest = latest_value(hy_oas, "BAMLH0A0HYM2")
hy_1m_change = one_month_change(hy_oas, "BAMLH0A0HYM2") * 100

wti_latest = latest_value(wti, "DCOILWTICO")
fed_latest = latest_value(fed, "DFF")
sofr_latest = latest_value(sofr, "SOFR")

# Signal rules
if spx_1m > 2 and vix_latest < 18:
    risk_regime = "Risk-on"
elif spx_1m < -2 or vix_latest > 25:
    risk_regime = "Risk-off"
else:
    risk_regime = "Neutral"

if curve_2s10s < 0:
    curve_signal = "Inverted"
elif curve_2s10s <= 30:
    curve_signal = "Flat"
else:
    curve_signal = "Normal"

if hy_1m_change > 15:
    credit_signal = "Widening"
elif hy_1m_change < -15:
    credit_signal = "Tightening"
else:
    credit_signal = "Stable"

# Dashboard
st.title("Macro & Market Risk Dashboard")
st.caption(f"Daily market snapshot | New York | {date.today()}")

col1, col2, col3 = st.columns(3)

col1.metric("Risk Regime", risk_regime, f"VIX {vix_latest:.1f}, S&P 1M {spx_1m:.1f}%")
col2.metric("Yield Curve", curve_signal, f"2s10s {curve_2s10s:.0f} bps")
col3.metric("Credit", credit_signal, f"HY OAS {hy_latest:.2f}%, 1M {hy_1m_change:.0f} bps")

col4, col5, col6 = st.columns(3)

col4.metric("Fed Funds", f"{fed_latest:.2f}%")
col5.metric("SOFR", f"{sofr_latest:.2f}%")
col6.metric("WTI Crude", f"${wti_latest:.2f}")

st.subheader("Rates")
rates_df = pd.merge(dgs2, dgs10, on="date", how="inner")
rates_df["2s10s_spread_bps"] = (rates_df["DGS10"] - rates_df["DGS2"]) * 100
st.line_chart(rates_df.set_index("date")[["DGS2", "DGS10"]])

st.subheader("Credit Conditions")
st.line_chart(hy_oas.set_index("date")["BAMLH0A0HYM2"])

st.subheader("Volatility")
st.line_chart(vix.set_index("date")["VIXCLS"])     