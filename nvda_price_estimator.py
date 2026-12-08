import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np

st.set_page_config(page_title="NVDA Price Estimator", page_icon="📈", layout="wide")

st.title("📈 NVIDIA (NVDA) Price Estimator")
st.caption("A scenario-based valuation tool — not a prediction or investment recommendation.")

@st.cache_data(ttl=900)
def get_data():
    ticker = yf.Ticker("NVDA")
    info = ticker.info
    hist = ticker.history(period="1y", auto_adjust=True)
    return info, hist

try:
    info, hist = get_data()
except Exception as e:
    st.error(f"Couldn't retrieve market data: {e}")
    st.info("Check your internet connection and try again.")
    st.stop()

price = info.get("currentPrice") or info.get("regularMarketPrice")
forward_eps = info.get("forwardEps")
trailing_eps = info.get("trailingEps")
company_name = info.get("longName", "NVIDIA")

if price is None:
    st.error("The data provider did not return a current share price. Try again later.")
    st.stop()

st.subheader(company_name)
c1, c2, c3 = st.columns(3)
c1.metric("Latest available share price", f"${price:,.2f}")
c2.metric("Forward EPS (provider estimate)",
          f"${forward_eps:.2f}" if forward_eps else "Unavailable")
c3.metric("Trailing EPS", f"${trailing_eps:.2f}" if trailing_eps else "Unavailable")

st.divider()
st.header("1. Set your assumptions")
st.write(
    "Start with the provider's forward EPS if available. Adjust growth and valuation "
    "multiples to see how different futures could affect the estimated share price."
)

left, right = st.columns(2)
with left:
    starting_eps_default = float(forward_eps or trailing_eps or 1.0)
    starting_eps = st.number_input(
        "Starting annual EPS ($)", min_value=0.01, value=starting_eps_default,
        step=0.25, help="Uses forward EPS when available; you can change it."
    )
    years = st.slider("Forecast horizon (years)", min_value=1, max_value=5, value=3)
with right:
    st.markdown("**Base-case assumptions**")
    growth = st.slider("Annual EPS growth", min_value=-20, max_value=100,
                       value=25, step=1, format="%d%%")
    pe = st.slider("Future P/E multiple", min_value=10, max_value=80,
                   value=35, step=1)

st.caption("P/E means price-to-earnings: how much investors pay for each $1 of annual earnings.")

st.header("2. Scenario analysis")
st.write("The three cases use different growth rates and P/E multiples. Change the base case above.")

scenarios = {
    "Bear case": {"growth": growth - 15, "pe": max(5, pe - 10)},
    "Base case": {"growth": growth, "pe": pe},
    "Bull case": {"growth": growth + 15, "pe": min(100, pe + 10)},
}

rows = []
for name, assumptions in scenarios.items():
    g = assumptions["growth"] / 100
    future_eps = starting_eps * ((1 + g) ** years)
    estimated_price = future_eps * assumptions["pe"]
    upside = (estimated_price / price - 1) * 100
    rows.append({
        "Scenario": name,
        "Annual EPS growth": f'{assumptions["growth"]}%',
        "Future P/E": assumptions["pe"],
        "Projected EPS": future_eps,
        "Estimated share price": estimated_price,
        "Difference vs. current price": upside,
    })

results = pd.DataFrame(rows)
st.dataframe(
    results.style.format({
        "Projected EPS": "${:.2f}",
        "Estimated share price": "${:.2f}",
        "Difference vs. current price": "{:+.1f}%"
    }),
    use_container_width=True,
    hide_index=True
)

base_estimate = results.loc[results["Scenario"] == "Base case", "Estimated share price"].iloc[0]
difference = (base_estimate / price - 1) * 100
m1, m2 = st.columns(2)
m1.metric(f"Base-case estimate in {years} year(s)", f"${base_estimate:,.2f}")
m2.metric("Base case vs. latest price", f"{difference:+.1f}%")

st.header("3. Historical price")
if not hist.empty:
    st.line_chart(hist["Close"], height=300)
    st.caption("One year of historical adjusted closing prices. Historical performance does not predict future results.")
else:
    st.warning("Historical price data is currently unavailable.")

st.header("4. Understand the limitations")
st.markdown("""
- **This is a scenario calculator, not an AI model.** It applies your assumptions to an earnings-based valuation formula.
- Forward EPS is an outside data provider's estimate and may change. Check the underlying financial reports.
- The P/E multiple can change substantially as growth expectations, competition, interest rates and market sentiment change.
- The model does not fully account for dilution, buybacks, cash, debt, changing margins or unexpected events.
- A calculated value is not a reliable guarantee of where the market price will trade.
""")

st.caption("Data source: Yahoo Finance via yfinance. Data may be delayed, incomplete, or unavailable.")

with st.expander("How is the estimate calculated?"):
    st.latex(r"Future\ EPS = Starting\ EPS \times (1 + Growth)^{Years}")
    st.latex(r"Estimated\ Price = Future\ EPS \times Future\ P/E")
    st.write(
        "Example: if starting EPS is $5, annual EPS growth is 25%, the horizon is 3 years, "
        "and the future P/E is 30, the model estimates 5 × 1.25³ × 30 = $351.56."
    )
