"""Reproduce every number and figure used in the report.  Run: python run_analysis.py"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from src.metrics import load_clean, product_metrics, classify_products, division_metrics, pareto, n_to_reach, hhi

OUT = Path("reports"); FIG = OUT / "figures"; FIG.mkdir(parents=True, exist_ok=True)
df, log = load_clean(return_log=True)
print("Cleaning log:", log)

pm = classify_products(product_metrics(df), margin_threshold=60, high_sales_pct=0.5)
dv = division_metrics(df)
pm.round(3).to_csv(OUT / "product_metrics.csv", index=False)
dv.round(3).to_csv(OUT / "division_metrics.csv", index=False)

tot_s, tot_p = df["Sales"].sum(), df["Gross Profit"].sum()
print(f"Revenue ${tot_s:,.2f} | GP ${tot_p:,.2f} | GM {tot_p/tot_s:.1%} | units {df['Units'].sum():,}")
ps = df.groupby("Product Name")
print("Products to 80% revenue:", n_to_reach(ps["Sales"].sum()), "| 80% profit:", n_to_reach(ps["Gross Profit"].sum()), "of", len(pm))
print("Profit HHI:", round(hhi(ps["Gross Profit"].sum())))
print("States to 80% profit:", n_to_reach(df.groupby("State/Province")["Gross Profit"].sum()), "of", df["State/Province"].nunique())
print("Top-3 state profit share: %.1f%%" % (df.groupby("State/Province")["Gross Profit"].sum().nlargest(3).sum() / tot_p * 100))
print(pm[["Product Name", "Gross_Margin_%", "Profit_per_Unit", "Segment", "Action"]].round(2).to_string(index=False))

# Scenario: what if Kazookles reached the Wonka-Gum-like 50% margin, or Wallpaper +10% price?
k = pm.set_index("Product Name")
kz = k.loc["Kazookles"]; lw = k.loc["Lickable Wallpaper"]
print("Kazookles: price %.2f cost %.2f -> $%.2f profit on $%.0f sales" % (kz.Price_per_Unit, kz.Cost_per_Unit, kz.Gross_Profit, kz.Sales))
print("Kazookles at 50%% margin would add $%.0f GP (+%.2f%% of total)" % (kz.Sales * .5 - kz.Gross_Profit, (kz.Sales * .5 - kz.Gross_Profit) / tot_p * 100))
print("Wallpaper +10%% price (no volume loss) adds $%.0f GP (+%.2f%%)" % (lw.Sales * .10, lw.Sales * .10 / tot_p * 100))

# Regional/ship-mode margin spread (is margin driven by product, not geography?)
for col in ["Region", "Ship Mode", "Country/Region"]:
    g = df.groupby(col).agg(S=("Sales", "sum"), G=("Gross Profit", "sum")); g["GM%"] = g.G / g.S * 100
    print(col, "margin range: %.1f%% - %.1f%%" % (g["GM%"].min(), g["GM%"].max()))

plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9})

# 1 leaderboard
s = pm.sort_values("Gross_Profit")
fig, ax = plt.subplots(figsize=(7, 4.5))
c = plt.cm.RdYlGn((s["Gross_Margin_%"] - 0) / 90)
ax.barh(s["Product Name"], s["Gross_Profit"], color=c)
for y, (gp, gm) in enumerate(zip(s["Gross_Profit"], s["Gross_Margin_%"])): ax.text(gp, y, f"  {gm:.0f}%", va="center", fontsize=7)
ax.set_xlabel("Gross profit ($)"); ax.set_title("Gross profit by product (label = gross margin)")
fig.tight_layout(); fig.savefig(FIG / "01_product_leaderboard.png"); plt.close()

# 2 margin vs revenue share bubble
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.scatter(pm["Revenue_Contribution_%"], pm["Gross_Margin_%"], s=pm["Gross_Profit"] / 40 + 15, alpha=.6, c="#2a6f97")
for _, r in pm.iterrows():
    if r["Revenue_Contribution_%"] > 0.4 or r["Gross_Margin_%"] < 45: ax.annotate(r["Product Name"].replace("Wonka Bar - ", ""), (r["Revenue_Contribution_%"], r["Gross_Margin_%"]), fontsize=7, xytext=(4, 4), textcoords="offset points")
ax.axhline(60, ls="--", c="grey"); ax.axvline(0.5, ls="--", c="grey")
ax.set_xscale("log"); ax.set_xlabel("Revenue contribution (%, log)"); ax.set_ylabel("Gross margin (%)"); ax.set_title("Margin vs revenue contribution (bubble = gross profit)")
fig.tight_layout(); fig.savefig(FIG / "02_margin_vs_revenue.png"); plt.close()

# 3 division revenue vs profit share
fig, ax = plt.subplots(figsize=(6, 4)); w = .38; x = range(len(dv))
ax.bar([i - w/2 for i in x], dv["Revenue_Share_%"], w, label="Revenue share"); ax.bar([i + w/2 for i in x], dv["Profit_Share_%"], w, label="Profit share")
ax.set_xticks(list(x)); ax.set_xticklabels([f"{d}\n(GM {m:.0f}%)" for d, m in zip(dv["Division"], dv["Gross_Margin_%"])]); ax.set_ylabel("%"); ax.legend(); ax.set_title("Division: revenue share vs profit share")
fig.tight_layout(); fig.savefig(FIG / "03_division_shares.png"); plt.close()

# 4 cost vs sales
fig, ax = plt.subplots(figsize=(6, 5)); ax.scatter(pm["Sales"], pm["Cost"], s=40, c="#bc4749")
lim = [pm[["Sales", "Cost"]].min().min() * .8, pm[["Sales", "Cost"]].max().max() * 1.2]; ax.plot(lim, lim, "--", c="grey", label="Break-even")
for _, r in pm.iterrows():
    if r["Product Name"] in ("Kazookles", "Lickable Wallpaper", "Wonka Gum") or r["Sales"] > 20000: ax.annotate(r["Product Name"].replace("Wonka Bar - ", ""), (r["Sales"], r["Cost"]), fontsize=7, xytext=(4, -8), textcoords="offset points")
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("Sales ($)"); ax.set_ylabel("Cost ($)"); ax.legend(); ax.set_title("Cost vs sales by product (log-log)")
fig.tight_layout(); fig.savefig(FIG / "04_cost_vs_sales.png"); plt.close()

# 5 pareto
pr = pareto(ps["Gross Profit"].sum())
fig, ax = plt.subplots(figsize=(7.5, 4.5)); ax.bar(range(len(pr)), pr["value"]); ax.set_xticks(range(len(pr))); ax.set_xticklabels([n.replace("Wonka Bar - ", "").replace("Wonka Bar -", "") for n in pr.index], rotation=60, ha="right", fontsize=7)
ax2 = ax.twinx(); ax2.plot(range(len(pr)), pr["cum_share_%"], "o-", c="#bc4749"); ax2.axhline(80, ls="--", c="grey"); ax2.set_ylim(0, 105); ax2.set_ylabel("Cumulative % of profit"); ax.set_ylabel("Gross profit ($)"); ax.set_title("Pareto: gross profit by product")
fig.tight_layout(); fig.savefig(FIG / "05_pareto_profit.png"); plt.close()

# 6 monthly portfolio margin (mix effect)
mm = df.groupby("Order Month").agg(S=("Sales", "sum"), G=("Gross Profit", "sum")); mm["gm"] = mm.G / mm.S * 100
fig, ax = plt.subplots(figsize=(7, 3.5)); ax.plot(mm.index, mm.gm, marker="o"); ax.set_ylim(60, 70); ax.set_ylabel("Portfolio gross margin (%)"); ax.set_title("Monthly portfolio margin (moves only with product mix)")
fig.tight_layout(); fig.savefig(FIG / "06_monthly_margin.png"); plt.close()
print("Monthly portfolio margin std (pp): %.2f" % mm.gm.std(), "| range %.1f-%.1f" % (mm.gm.min(), mm.gm.max()))
print("Figures written to", FIG)
