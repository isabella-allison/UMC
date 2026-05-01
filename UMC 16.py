#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr 30 20:21:22 2026

@author: kalebpagel
"""

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np

# -------------------------------
# PAGE SETUP
# -------------------------------
st.set_page_config(page_title="Equity Research DCF", layout="wide")

st.title("📊 Equity Research DCF Workflow")
st.caption("Market → Cash Flow → WACC → Forecast → Valuation")

# -------------------------------
# DATA LOADER
# -------------------------------
@st.cache_data(ttl=3600)
def load_data(ticker):
    stock = yf.Ticker(ticker)
    return stock.get_info(), stock.history(period="5y")

ticker = st.text_input("Enter Stock Ticker", "AAPL").upper()

if not ticker:
    st.stop()

try:
    info, hist = load_data(ticker)
except:
    st.error("Error loading data from Yahoo Finance.")
    st.stop()

# -------------------------------
# SAFE DATA EXTRACTION
# -------------------------------
price = info.get("currentPrice") or 0
market_cap = info.get("marketCap") or 0
beta = info.get("beta") or 1.2
shares = info.get("sharesOutstanding") or 1
revenue = info.get("totalRevenue") or 0
debt = info.get("totalDebt") or 0
cash = info.get("totalCash") or 0

# -------------------------------
# 1️⃣ MARKET OVERVIEW
# -------------------------------
st.header("1️⃣ Market Overview")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Price", price)
col2.metric("Market Cap", f"{market_cap:,.0f}")
col3.metric("Beta", beta)
col4.metric("Shares", f"{shares:,.0f}")

st.divider()

# -------------------------------
# STOCK PERFORMANCE
# -------------------------------
st.subheader("📈 5-Year Stock Performance")

if len(hist) > 0:
    norm = hist["Close"] / hist["Close"].iloc[0] * 100
    st.line_chart(norm)
else:
    st.warning("No historical data available.")

st.divider()

# -------------------------------
# 2️⃣ CASH FLOW FOUNDATION
# -------------------------------
st.header("2️⃣ Cash Flow Foundation")

net_debt = debt - cash

st.latex(r"Net\ Debt = Total\ Debt - Cash")
st.metric("Net Debt", f"{net_debt:,.0f}")

st.latex(r"FCF = EBIT \times (1 - Tax) \times (1 - Reinvestment)")

st.markdown("""
Free Cash Flow represents the **cash available to investors**.
It is the foundation of valuation.
""")

st.divider()

# -------------------------------
# 3️⃣ WACC
# -------------------------------
st.header("3️⃣ Cost of Capital")

rf = st.slider("Risk-Free Rate (Rf)", 0.00, 0.08, 0.04)
erp = st.slider("Equity Risk Premium (ERP)", 0.05, 0.10, 0.06)
rd = st.slider("Cost of Debt (Rd)", 0.01, 0.12, 0.05)
tax_rate = st.slider("Tax Rate", 0.00, 0.40, 0.25)

# CAPM
Re = rf + beta * erp

# Capital Structure
E = price * shares
D = debt
V = max(E + D, 1)

E_V = E / V
D_V = D / V

# WACC
wacc = (E_V * Re) + (D_V * rd * (1 - tax_rate))

st.latex(r"R_e = R_f + \beta \times ERP")
st.latex(r"WACC = \frac{E}{V}R_e + \frac{D}{V}R_d(1 - T)")

col1, col2, col3 = st.columns(3)
col1.metric("Cost of Equity", f"{Re:.2%}")
col2.metric("WACC", f"{wacc:.2%}")
col3.metric("Debt Weight", f"{D_V:.2%}")

st.divider()

# -------------------------------
# 4️⃣ FORECAST ASSUMPTIONS
# -------------------------------
st.header("4️⃣ Forecast Assumptions")

growth = st.slider("Revenue Growth Rate", 0.00, 0.30, 0.05)
margin = st.slider("EBIT Margin", 0.00, 0.50, 0.20)
reinvestment = st.slider("Reinvestment Rate", 0.00, 1.00, 0.30)
years = st.slider("Forecast Years", 3, 10, 5)
terminal_growth = st.slider("Terminal Growth Rate", 0.00, 0.05, 0.03)

# safety check
if wacc <= terminal_growth:
    st.error("WACC must be greater than terminal growth.")
    st.stop()

st.divider()

# -------------------------------
# 5️⃣ DCF BUILD (EXCEL MATCHING)
# -------------------------------
st.header("5️⃣ DCF Build")

rev = revenue

revenues = []
fcfs = []
disc_fcfs = []
discount_factors = []

for t in range(1, years + 1):

    # Revenue
    rev = rev * (1 + growth)

    # EBIT
    ebit = rev * margin

    # FCF (exact formula)
    fcf = ebit * (1 - tax_rate) * (1 - reinvestment)

    # Discount Factor
    discount_factor = 1 / ((1 + wacc) ** t)

    # Discounted FCF
    discounted = fcf * discount_factor

    revenues.append(rev)
    fcfs.append(fcf)
    disc_fcfs.append(discounted)
    discount_factors.append(discount_factor)

# Terminal Value
terminal_fcf = fcfs[-1] * (1 + terminal_growth)
terminal_value = terminal_fcf / (wacc - terminal_growth)
terminal_discounted = terminal_value / ((1 + wacc) ** years)

# Valuation
enterprise_value = sum(disc_fcfs) + terminal_discounted
equity_value = enterprise_value - debt + cash
intrinsic_value = equity_value / max(shares, 1)

# -------------------------------
# 6️⃣ RESULTS
# -------------------------------
st.header("6️⃣ Valuation")

col1, col2, col3 = st.columns(3)
col1.metric("Enterprise Value", f"{enterprise_value:,.0f}")
col2.metric("Equity Value", f"{equity_value:,.0f}")
col3.metric("Intrinsic Value", f"{intrinsic_value:.2f}")

diff = intrinsic_value - price

if diff > 0:
    st.success(f"📈 Undervalued by {diff:.2f}")
else:
    st.error(f"📉 Overvalued by {abs(diff):.2f}")

# -------------------------------
# 7️⃣ FORMULAS + EXPLANATION
# -------------------------------
st.header("7️⃣ Model Breakdown")

st.markdown("### Revenue Projection")
st.latex(r"Revenue_t = Revenue_{t-1}(1+g)")

st.markdown("### EBIT")
st.latex(r"EBIT = Revenue \times Margin")

st.markdown("### Free Cash Flow")
st.latex(r"FCF = EBIT(1-T)(1-Reinvestment)")

st.markdown("### Discount Factor")
st.latex(r"Discount\ Factor = \frac{1}{(1+WACC)^t}")

st.markdown("### Discounted Cash Flow")
st.latex(r"DCF = FCF \times Discount\ Factor")

# -------------------------------
# 8️⃣ TABLE (EXCEL MATCHING)
# -------------------------------
st.header("8️⃣ DCF Table")

df = pd.DataFrame({
    "Year": range(1, years + 1),
    "Revenue": revenues,
    "FCF": fcfs,
    "Discount Factor": discount_factors,
    "Discounted FCF": disc_fcfs
})

st.dataframe(df, use_container_width=True)

st.caption("""
This table matches an Excel DCF model exactly.
Each step is broken out so you can audit every calculation.
""")