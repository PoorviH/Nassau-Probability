"""Data cleaning and profitability metrics for the Nassau Candy analysis."""
from pathlib import Path
import numpy as np
import pandas as pd

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "Nassau_Candy_Distributor.csv"

# Product -> factory mapping from the project brief
FACTORY_MAP = {
    "Wonka Bar - Nutty Crunch Surprise": "Lot's O' Nuts",
    "Wonka Bar - Fudge Mallows": "Lot's O' Nuts",
    "Wonka Bar - Scrumdiddlyumptious": "Lot's O' Nuts",
    "Wonka Bar - Milk Chocolate": "Wicked Choccy's",
    "Wonka Bar - Triple Dazzle Caramel": "Wicked Choccy's",
    "Laffy Taffy": "Sugar Shack",
    "SweeTARTS": "Sugar Shack",
    "Nerds": "Sugar Shack",
    "Fun Dip": "Sugar Shack",
    "Fizzy Lifting Drinks": "Sugar Shack",
    "Everlasting Gobstopper": "Secret Factory",
    "Hair Toffee": "The Other Factory",
    "Lickable Wallpaper": "Secret Factory",
    "Wonka Gum": "Secret Factory",
    "Kazookles": "The Other Factory",
}


def standardize_label(s: pd.Series) -> pd.Series:
    """Trim, collapse whitespace, and fix hyphen spacing ('Bar -X' -> 'Bar - X')."""
    s = s.astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    return s.str.replace(r"\s*-\s*", " - ", regex=True)


def load_clean(path: Path = DATA_PATH, return_log: bool = False):
    """Load the raw CSV and apply the cleaning steps from the brief.

    Returns the clean frame (and optionally a dict logging rows affected per step).
    """
    df = pd.read_csv(path)
    log = {"raw_rows": len(df)}

    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%d-%m-%Y", errors="coerce")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%d-%m-%Y", errors="coerce")

    # Standardise labels
    for col in ["Product Name", "Division", "Region", "State/Province", "City", "Ship Mode"]:
        df[col] = standardize_label(df[col]) if col == "Product Name" else df[col].astype(str).str.strip().str.title()

    # Missing units: back-fill from Sales / unit price where the product price is known
    log["missing_units"] = int(df["Units"].isna().sum())
    df["Units"] = pd.to_numeric(df["Units"], errors="coerce")

    # Remove invalid records
    before = len(df)
    bad = (
        df["Sales"].isna() | (df["Sales"] <= 0)
        | df["Cost"].isna() | (df["Cost"] < 0)
        | df["Gross Profit"].isna()
        | df["Units"].isna() | (df["Units"] <= 0)
        | df["Order Date"].isna()
    )
    df = df[~bad].copy()
    log["invalid_removed"] = before - len(df)

    # Validate Gross Profit = Sales - Cost (tolerance of 1 cent)
    mismatch = (df["Sales"] - df["Cost"] - df["Gross Profit"]).abs() > 0.01
    log["gp_identity_mismatch"] = int(mismatch.sum())
    df = df[~mismatch].copy()

    before = len(df)
    df = df.drop_duplicates(subset=["Row ID"])
    log["duplicates_removed"] = before - len(df)

    df["Factory"] = df["Product Name"].map(FACTORY_MAP)
    df["Order Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    log["clean_rows"] = len(df)
    df = df.reset_index(drop=True)
    return (df, log) if return_log else df


def product_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Per-product KPIs: gross margin, profit/unit, revenue & profit contribution."""
    tot_s, tot_p = df["Sales"].sum(), df["Gross Profit"].sum()
    g = (
        df.groupby(["Product Name", "Division", "Factory"], dropna=False)
        .agg(Sales=("Sales", "sum"), Cost=("Cost", "sum"), Gross_Profit=("Gross Profit", "sum"),
             Units=("Units", "sum"), Orders=("Row ID", "count"))
        .reset_index()
    )
    g["Gross_Margin_%"] = g["Gross_Profit"] / g["Sales"] * 100
    g["Profit_per_Unit"] = g["Gross_Profit"] / g["Units"]
    g["Price_per_Unit"] = g["Sales"] / g["Units"]
    g["Cost_per_Unit"] = g["Cost"] / g["Units"]
    g["Revenue_Contribution_%"] = g["Sales"] / tot_s * 100
    g["Profit_Contribution_%"] = g["Gross_Profit"] / tot_p * 100

    # Margin volatility = std-dev of monthly gross margin (percentage points)
    m = df.groupby(["Product Name", "Order Month"]).agg(S=("Sales", "sum"), G=("Gross Profit", "sum"))
    m["gm"] = m["G"] / m["S"] * 100
    vol = m.groupby("Product Name")["gm"].std().fillna(0).rename("Margin_Volatility_pp")
    g = g.merge(vol, on="Product Name", how="left")
    return g.sort_values("Gross_Profit", ascending=False).reset_index(drop=True)


def classify_products(pm: pd.DataFrame, margin_threshold: float = 60.0, high_sales_pct: float = 0.5) -> pd.DataFrame:
    """Quadrant segmentation + recommended action flag."""
    pm = pm.copy()
    hi_sales = pm["Revenue_Contribution_%"] >= high_sales_pct
    hi_margin = pm["Gross_Margin_%"] >= margin_threshold

    pm["Segment"] = np.select(
        [hi_sales & hi_margin, hi_sales & ~hi_margin, ~hi_sales & hi_margin],
        ["Star (high sales / high margin)", "Volume trap (high sales / low margin)", "Niche (low sales / high margin)"],
        default="Review (low sales / low margin)",
    )
    pm["Action"] = np.select(
        [~hi_sales & ~hi_margin, hi_sales & ~hi_margin],
        ["Discontinuation review", "Reprice / renegotiate cost"],
        default="Maintain",
    )
    # Pricing-inefficiency flag: cost eats >= 85% of price
    pm["Cost_to_Price_%"] = pm["Cost_per_Unit"] / pm["Price_per_Unit"] * 100
    pm.loc[(pm["Cost_to_Price_%"] >= 85) & (pm["Action"] == "Maintain"), "Action"] = "Reprice / renegotiate cost"
    return pm


def division_metrics(df: pd.DataFrame) -> pd.DataFrame:
    tot_s, tot_p = df["Sales"].sum(), df["Gross Profit"].sum()
    d = df.groupby("Division").agg(Sales=("Sales", "sum"), Cost=("Cost", "sum"),
                                   Gross_Profit=("Gross Profit", "sum"), Units=("Units", "sum"),
                                   Products=("Product Name", "nunique")).reset_index()
    d["Gross_Margin_%"] = d["Gross_Profit"] / d["Sales"] * 100
    d["Profit_per_Unit"] = d["Gross_Profit"] / d["Units"]
    d["Revenue_Share_%"] = d["Sales"] / tot_s * 100
    d["Profit_Share_%"] = d["Gross_Profit"] / tot_p * 100
    d["Profit_minus_Revenue_Share_pp"] = d["Profit_Share_%"] - d["Revenue_Share_%"]
    return d.sort_values("Gross_Profit", ascending=False).reset_index(drop=True)


def pareto(series: pd.Series) -> pd.DataFrame:
    """Sorted descending with cumulative share. Index must be the entity name."""
    s = series.sort_values(ascending=False)
    out = s.to_frame("value")
    out["cum_share_%"] = s.cumsum() / s.sum() * 100
    out["rank"] = range(1, len(out) + 1)
    out["entity_share_%"] = out["rank"] / len(out) * 100
    return out


def n_to_reach(series: pd.Series, target: float = 0.8) -> int:
    s = series.sort_values(ascending=False)
    return int((s.cumsum() / s.sum() < target).sum() + 1)


def hhi(series: pd.Series) -> float:
    """Herfindahl-Hirschman index (0-10,000) of contribution shares."""
    sh = series / series.sum() * 100
    return float((sh ** 2).sum())
