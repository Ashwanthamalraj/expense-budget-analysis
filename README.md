# Personal Expense & Budget Analysis

**Tech stack:** Python · Pandas · NumPy · Matplotlib · MySQL

Analyses monthly expenses, spending categories, savings trends and budget overruns for a 12-month period (Jan–Dec 2025, amounts in INR).

## 1. Objectives
1. Store income, expenses and budgets in a normalised MySQL database.
2. Measure monthly income, expense, savings and savings rate.
3. Find where the money goes (category, weekday, payment method).
4. Compare actual spending with budget and detect overruns.
5. Identify trends, forecast savings and flag unusual expenses.
6. Turn the findings into practical recommendations.

## 2. Project structure
```
expense_budget_analysis/
├── data/                 categories.csv, expenses.csv, income.csv, budgets.csv
├── sql/
│   ├── schema.sql        database + 4 tables (PK, FK, indexes, constraints)
│   └── queries.sql       8 analytical SQL queries
├── src/
│   ├── generate_data.py  creates the dataset (replace with your own data)
│   ├── load_to_mysql.py  creates the DB and loads the CSVs
│   └── analysis.py       cleaning, analysis, charts, insights
├── outputs/
│   ├── charts/           7 PNG charts
│   ├── tables/           monthly, category, budget-vs-actual, anomalies CSVs
│   └── summary.txt       key insights + recommendations
├── requirements.txt
└── README.md
```

## 3. How to run
```bash
pip install -r requirements.txt

# (A) Quick run using the CSV files - no database needed
python src/generate_data.py      # optional: regenerate data
python src/analysis.py

# (B) Full run with MySQL
mysql -u root -p < sql/schema.sql            # or let load_to_mysql.py do it
export MYSQL_USER=root MYSQL_PASSWORD=yourpassword      # Windows: set VAR=value
python src/load_to_mysql.py                  # loads CSV -> MySQL
USE_MYSQL=1 python src/analysis.py           # analysis reads from MySQL
mysql -u root -p < sql/queries.sql           # run the SQL analysis
```

## 4. Database design
| Table | Key columns |
|---|---|
| `categories` | category_id (PK), category_name (unique) |
| `expenses` | expense_id (PK), expense_date, category_id (FK), description, amount, payment_method |
| `income` | income_id (PK), income_date, source, amount |
| `budgets` | budget_id (PK), budget_month, category_id (FK), budget_amount — unique per (month, category) |

## 5. Methodology
1. **Load** – from MySQL (JOINs expenses/budgets with categories) or CSV.
2. **Clean** – remove duplicates, nulls and non-positive amounts; derive `month` and `weekday`.
3. **Monthly summary** – income, expense, savings, savings rate, month-over-month change, 3-month rolling average, cumulative savings.
4. **Category analysis** – total, share %, transaction count, average transaction.
5. **Budget vs actual** – variance (₹ and %) per category-month, overrun flag.
6. **Trend & forecast** – linear regression (`np.polyfit`) on monthly savings and expenses, 3-month projection.
7. **Anomaly detection** – per-category z-score; expenses with z > 2.5 are flagged.
8. **Visualisation & insights** – 7 charts and an auto-generated insight report.

## 6. Key findings (from the 2025 dataset)
| Metric | Result |
|---|---|
| Total income / expenses | ₹5,92,000 / ₹4,31,011 |
| Overall savings | ₹1,60,989 (27.2% savings rate) |
| Average monthly expense | ₹35,918 |
| Spending vs total budget | 8.0% under budget |
| Highest / lowest spend month | December (₹41,350) / July (₹29,423) |
| Best / worst savings month | February (36.0%) / October (12.1%) |
| Top categories | Rent 33%, Groceries 14%, Shopping 11% |
| Fixed costs (rent, utilities, subscriptions) | 45% of spending |
| Weekend share of spending | 32% (2 of 7 days) |
| Category-months over budget | 46 of 144 (32%) |
| Largest overruns | Travel (₹11,104), Utilities (₹8,070), Shopping (₹6,131) |
| Always within budget | Health, Rent, Subscriptions |
| Savings trend | −₹426 per month (slowly declining) |

**Observations**
- Overall spending is under budget, but this hides category-level problems: Travel, Utilities and Shopping regularly overshoot while Education and Health are under-used.
- October–December is the weakest period for savings because festive shopping, entertainment, dining and travel all rise together.
- Utilities overrun in 9 of 12 months, so the budget is probably set too low rather than the spending being excessive.
- Savings follow a slightly downward linear trend, driven by the year-end spending spike.

## 7. Recommendations
1. Re-base the Utilities budget and trim Shopping/Dining in festive months.
2. Build a monthly sinking fund for Travel and festive expenses instead of absorbing them in one month.
3. Automate savings on salary day to protect the savings rate.
4. Reallocate unused Education/Health budget to the categories that overrun.
5. Review flagged anomalies monthly.

## 8. Limitations & future work
- The bundled dataset is synthetic; run the pipeline on real bank/UPI statements for real insights.
- The forecast is a simple linear trend; with more data use seasonal models (e.g. SARIMA/Prophet).
- Future work: Streamlit/Power BI dashboard, automatic categorisation of bank statements, email alerts at 80% of budget.

## 9. Skills demonstrated
SQL schema design, joins, aggregation and window functions · Pandas data cleaning and group-by analysis · NumPy regression and z-scores · Matplotlib visualisation · Python–MySQL integration · turning data into business recommendations.
