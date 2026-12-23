# Nassau Candy: Product Line Profitability & Margin Performance

End-to-end data analyst portfolio project: cleaning, KPI engineering, EDA, Pareto/concentration analysis, cost diagnostics, and a Streamlit dashboard.

## Structure
```
app.py                  Streamlit dashboard (4 modules, 4 filters)
run_analysis.py         Reproduces all numbers + figures
src/metrics.py          Cleaning + KPI functions
data/                   Source CSV
reports/REPORT.md       Research paper (EDA, insights, recommendations)
reports/EXECUTIVE_SUMMARY.md
reports/figures/        Charts used in the report
reports/*.csv           Product and division metric tables
```
## Run
```bash
pip install -r requirements.txt
python run_analysis.py
streamlit run app.py
```
## Dashboard
Modules: Product overview (leaderboard, contribution charts) | Division performance | Cost vs margin diagnostics (scatter, risk flags) | Profit concentration (Pareto, HHI).
Filters: date range, division, margin-threshold slider, high-sales cutoff slider, product search.

## Skills demonstrated
pandas data validation, KPI design, segmentation, Pareto/HHI concentration, scenario sizing, Plotly + Streamlit, reproducible reporting.
