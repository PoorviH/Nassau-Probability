"""Nassau Candy - Product Line Profitability & Margin Performance dashboard.

Run:  streamlit run app.py
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.metrics import (load_clean, product_metrics, classify_products, division_metrics,
                         pareto, n_to_reach, hhi)

st.set_page_config(page_title="Nassau Candy Profitability", page_icon="🍬", layout="wide")


@st.cache_data
def get_data() -> pd.DataFrame:
    return load_clean()


raw = get_data()

# ---------------- Sidebar: user capabilities ----------------
st.sidebar.header("Filters")
dmin, dmax = raw["Order Date"].min().date(), raw["Order Date"].max().date()
date_range = st.sidebar.date_input("Order date range", (dmin, dmax), min_value=dmin, max_value=dmax)
if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = date_range
else:
    start, end = dmin, dmax

divisions = sorted(raw["Division"].unique())
sel_div = st.sidebar.multiselect("Division", divisions, default=divisions)
margin_thr = st.sidebar.slider("Margin threshold (%)", 0, 90, 60, help="Products below this gross margin are treated as 'low margin'.")
sales_thr = st.sidebar.slider("High-sales cutoff (% of revenue)", 0.0, 5.0, 0.5, 0.1,
                              help="Products at or above this revenue share count as 'high sales'.")
search = st.sidebar.text_input("Product search", placeholder="e.g. Wonka, Gum, Kazookles")

df = raw[(raw["Order Date"].dt.date >= start) & (raw["Order Date"].dt.date <= end) & raw["Division"].isin(sel_div)]
if search:
    df = df[df["Product Name"].str.contains(search, case=False, na=False)]

st.title("🍬 Nassau Candy: Product Line Profitability")
if df.empty:
    st.warning("No records match the current filters.")
    st.stop()

pm = classify_products(product_metrics(df), margin_thr, sales_thr)
dv = division_metrics(df)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Revenue", f"${df['Sales'].sum():,.0f}")
c2.metric("Gross profit", f"${df['Gross Profit'].sum():,.0f}")
c3.metric("Gross margin", f"{df['Gross Profit'].sum() / df['Sales'].sum() * 100:.1f}%")
c4.metric("Profit / unit", f"${df['Gross Profit'].sum() / df['Units'].sum():.2f}")
c5.metric("Products flagged", int((pm["Action"] != "Maintain").sum()))

tab1, tab2, tab3, tab4 = st.tabs(["Product overview", "Division performance", "Cost vs margin diagnostics", "Profit concentration"])

# ---------------- Tab 1 ----------------
with tab1:
    st.subheader("Product margin leaderboard")
    rank_by = st.radio("Rank by", ["Gross_Profit", "Gross_Margin_%", "Profit_per_Unit", "Sales"], horizontal=True)
    lb = pm.sort_values(rank_by, ascending=False)
    show = lb[["Product Name", "Division", "Factory", "Sales", "Gross_Profit", "Gross_Margin_%", "Profit_per_Unit",
               "Revenue_Contribution_%", "Profit_Contribution_%", "Margin_Volatility_pp", "Segment"]]
    st.dataframe(show.style.format({"Sales": "${:,.0f}", "Gross_Profit": "${:,.0f}", "Gross_Margin_%": "{:.1f}%",
                                    "Profit_per_Unit": "${:.2f}", "Revenue_Contribution_%": "{:.2f}%",
                                    "Profit_Contribution_%": "{:.2f}%", "Margin_Volatility_pp": "{:.2f}"}),
                 width="stretch", hide_index=True)
    a, b = st.columns(2)
    fig = px.bar(lb, x="Gross_Profit", y="Product Name", orientation="h", color="Gross_Margin_%",
                 color_continuous_scale="RdYlGn", title="Gross profit by product (colour = margin %)")
    fig.update_yaxes(autorange="reversed")
    a.plotly_chart(fig, width="stretch")
    comp = pm.melt(id_vars="Product Name", value_vars=["Revenue_Contribution_%", "Profit_Contribution_%"],
                   var_name="Metric", value_name="Share %")
    fig = px.bar(comp, x="Product Name", y="Share %", color="Metric", barmode="group",
                 title="Revenue vs profit contribution")
    b.plotly_chart(fig, width="stretch")
    st.caption("Margin volatility is the std-dev of monthly gross margin per product. In this dataset each product sells at a "
               "fixed price and cost, so it is ~0; margin swings only come from product mix.")

# ---------------- Tab 2 ----------------
with tab2:
    st.subheader("Division performance")
    a, b = st.columns(2)
    long = dv.melt(id_vars="Division", value_vars=["Sales", "Gross_Profit"], var_name="Metric", value_name="USD")
    a.plotly_chart(px.bar(long, x="Division", y="USD", color="Metric", barmode="group", title="Revenue vs gross profit"),
                   width="stretch")
    b.plotly_chart(px.bar(dv, x="Division", y="Gross_Margin_%", color="Division", text_auto=".1f",
                          title="Gross margin by division (%)"), width="stretch")
    st.dataframe(dv.style.format({"Sales": "${:,.0f}", "Cost": "${:,.0f}", "Gross_Profit": "${:,.0f}",
                                  "Gross_Margin_%": "{:.1f}%", "Profit_per_Unit": "${:.2f}",
                                  "Revenue_Share_%": "{:.1f}%", "Profit_Share_%": "{:.1f}%",
                                  "Profit_minus_Revenue_Share_pp": "{:+.2f}"}), width="stretch", hide_index=True)
    st.caption("A positive 'Profit minus Revenue share' means the division earns more of the profit than its share of revenue (efficient).")
    fig = px.box(df.assign(Line_Margin=df["Gross Profit"] / df["Sales"] * 100), x="Division", y="Line_Margin",
                 color="Division", points="all", title="Order-line margin distribution by division")
    st.plotly_chart(fig, width="stretch")
    fac = df.groupby("Factory").agg(Sales=("Sales", "sum"), Gross_Profit=("Gross Profit", "sum")).reset_index()
    fac["Gross_Margin_%"] = fac["Gross_Profit"] / fac["Sales"] * 100
    st.markdown("**By factory (from the product-factory mapping)**")
    st.dataframe(fac.sort_values("Gross_Profit", ascending=False).style.format(
        {"Sales": "${:,.0f}", "Gross_Profit": "${:,.0f}", "Gross_Margin_%": "{:.1f}%"}), width="stretch", hide_index=True)

# ---------------- Tab 3 ----------------
with tab3:
    st.subheader("Cost vs sales diagnostics")
    fig = px.scatter(pm, x="Sales", y="Cost", size="Units", color="Segment", hover_name="Product Name",
                     hover_data={"Gross_Margin_%": ":.1f", "Profit_per_Unit": ":.2f"}, log_x=True, log_y=True,
                     title="Cost vs sales per product (log scale; bubble = units). Below the diagonal = profitable")
    lo, hi = min(pm["Sales"].min(), pm["Cost"].min()), max(pm["Sales"].max(), pm["Cost"].max())
    fig.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", line=dict(dash="dash", color="grey"), name="Break-even"))
    st.plotly_chart(fig, width="stretch")
    fig = px.scatter(pm, x="Revenue_Contribution_%", y="Gross_Margin_%", color="Segment", hover_name="Product Name",
                     title="Margin vs revenue contribution")
    fig.add_hline(y=margin_thr, line_dash="dash")
    fig.add_vline(x=sales_thr, line_dash="dash")
    st.plotly_chart(fig, width="stretch")
    st.markdown("**Margin risk flags**")
    flags = pm[pm["Action"] != "Maintain"][["Product Name", "Division", "Gross_Margin_%", "Price_per_Unit", "Cost_per_Unit",
                                            "Cost_to_Price_%", "Revenue_Contribution_%", "Segment", "Action"]]
    if flags.empty:
        st.success("No products fall below the current thresholds.")
    else:
        st.dataframe(flags.style.format({"Gross_Margin_%": "{:.1f}%", "Price_per_Unit": "${:.2f}", "Cost_per_Unit": "${:.2f}",
                                         "Cost_to_Price_%": "{:.1f}%", "Revenue_Contribution_%": "{:.2f}%"}),
                     width="stretch", hide_index=True)

# ---------------- Tab 4 ----------------
with tab4:
    st.subheader("Profit concentration (Pareto)")
    metric = st.radio("Pareto on", ["Gross Profit", "Sales"], horizontal=True)
    entity = st.radio("Across", ["Product Name", "State/Province"], horizontal=True)
    s = df.groupby(entity)[metric].sum()
    pr = pareto(s).reset_index()
    fig = go.Figure()
    fig.add_bar(x=pr[entity], y=pr["value"], name=metric)
    fig.add_scatter(x=pr[entity], y=pr["cum_share_%"], name="Cumulative %", yaxis="y2", mode="lines+markers")
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", range=[0, 105], title="Cumulative %"),
                      yaxis_title=metric, title=f"Pareto of {metric} by {entity}", xaxis_tickangle=-45)
    fig.add_hline(y=80, line_dash="dash", line_color="grey", yref="y2")
    st.plotly_chart(fig, width="stretch")

    ps = df.groupby("Product Name")
    n_prod = df["Product Name"].nunique()
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Products for 80% of revenue", f"{n_to_reach(ps['Sales'].sum())} of {n_prod}")
    k2.metric("Products for 80% of profit", f"{n_to_reach(ps['Gross Profit'].sum())} of {n_prod}")
    k3.metric("Top product profit share", f"{ps['Gross Profit'].sum().max() / df['Gross Profit'].sum() * 100:.1f}%")
    h = hhi(ps["Gross Profit"].sum())
    k4.metric("Profit HHI", f"{h:,.0f}", help="Herfindahl index of product profit shares: <1,500 diversified, 1,500-2,500 moderate, >2,500 concentrated")
    top_div = dv.iloc[0]
    if h > 2500 or top_div["Profit_Share_%"] > 80:
        st.error(f"Dependency risk: the {top_div['Division']} division generates {top_div['Profit_Share_%']:.0f}% of profit; HHI = {h:,.0f}.")
    else:
        st.success(f"Profit is reasonably diversified (HHI = {h:,.0f}).")
    st.markdown("**Regional / state dependency**")
    reg = df.groupby("Region").agg(Sales=("Sales", "sum"), Gross_Profit=("Gross Profit", "sum")).reset_index()
    reg["Profit_Share_%"] = reg["Gross_Profit"] / reg["Gross_Profit"].sum() * 100
    st.plotly_chart(px.pie(reg, names="Region", values="Gross_Profit", hole=0.45, title="Profit by region"), width="stretch")
