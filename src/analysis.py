"""
Personal Expense & Budget Analysis
Stack: Python, Pandas, NumPy, Matplotlib, MySQL

Run with CSV data (default):      python src/analysis.py
Run reading from MySQL:           USE_MYSQL=1 python src/analysis.py
"""
import os
from pathlib import Path
from urllib.parse import quote_plus

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
CHARTS = ROOT / "outputs" / "charts"
TABLES = ROOT / "outputs" / "tables"
CHARTS.mkdir(parents=True, exist_ok=True)
TABLES.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25, "font.size": 10})
BLUE, RED, GREEN, GREY = "#2f6fdb", "#d64545", "#2e9e6b", "#8a8f98"
rupee = lambda x: f"₹{x:,.0f}"


# ---------------------------------------------------------------- 1. LOAD
def load_data():
    if os.getenv("USE_MYSQL", "0") == "1":
        from sqlalchemy import create_engine
        u, p = os.getenv("MYSQL_USER", "root"), quote_plus(os.getenv("MYSQL_PASSWORD", ""))
        h, port = os.getenv("MYSQL_HOST", "localhost"), os.getenv("MYSQL_PORT", "3306")
        eng = create_engine(f"mysql+pymysql://{u}:{p}@{h}:{port}/expense_tracker")
        exp = pd.read_sql("""SELECT e.expense_id, e.expense_date, c.category_name AS category,
                                    e.description, e.amount, e.payment_method
                             FROM expenses e JOIN categories c USING (category_id)""",
                          eng, parse_dates=["expense_date"])
        inc = pd.read_sql("SELECT * FROM income", eng, parse_dates=["income_date"])
        bud = pd.read_sql("""SELECT b.budget_month, c.category_name AS category, b.budget_amount
                             FROM budgets b JOIN categories c USING (category_id)""",
                          eng, parse_dates=["budget_month"])
        for df, col in ((exp, "amount"), (inc, "amount"), (bud, "budget_amount")):
            df[col] = df[col].astype(float)
        print("Data source: MySQL")
    else:
        d = ROOT / "data"
        cats = pd.read_csv(d / "categories.csv")
        exp = pd.read_csv(d / "expenses.csv", parse_dates=["expense_date"]).merge(cats, on="category_id")
        exp = exp.rename(columns={"category_name": "category"}).drop(columns="category_id")
        inc = pd.read_csv(d / "income.csv", parse_dates=["income_date"])
        bud = pd.read_csv(d / "budgets.csv", parse_dates=["budget_month"]).merge(cats, on="category_id")
        bud = bud.rename(columns={"category_name": "category"}).drop(columns=["category_id", "budget_id"])
        print("Data source: CSV files")
    return exp, inc, bud


# ---------------------------------------------------------------- 2. CLEAN
def clean(exp, inc, bud):
    n0 = len(exp)
    exp = exp.drop_duplicates("expense_id").dropna(subset=["expense_date", "amount", "category"])
    exp = exp[exp["amount"] > 0].copy()
    print(f"Cleaning: {n0} -> {len(exp)} expense rows ({n0 - len(exp)} removed)")
    exp["month"] = exp["expense_date"].dt.to_period("M").dt.to_timestamp()
    exp["weekday"] = exp["expense_date"].dt.day_name()
    inc["month"] = inc["income_date"].dt.to_period("M").dt.to_timestamp()
    return exp, inc, bud


# ---------------------------------------------------------------- 3. ANALYSIS
def monthly_summary(exp, inc):
    m = pd.DataFrame({"income": inc.groupby("month")["amount"].sum(),
                      "expense": exp.groupby("month")["amount"].sum()}).fillna(0)
    m["savings"] = m["income"] - m["expense"]
    m["savings_rate_pct"] = (m["savings"] / m["income"] * 100).round(1)
    m["expense_mom_pct"] = (m["expense"].pct_change() * 100).round(1)
    m["savings_3m_avg"] = m["savings"].rolling(3, min_periods=1).mean().round(0)
    m["cumulative_savings"] = m["savings"].cumsum()
    return m


def category_summary(exp):
    c = exp.groupby("category")["amount"].agg(total="sum", transactions="count", avg_txn="mean")
    c["share_pct"] = (c["total"] / c["total"].sum() * 100).round(1)
    return c.sort_values("total", ascending=False).round(2)


def budget_vs_actual(exp, bud):
    actual = exp.groupby(["month", "category"])["amount"].sum().rename("actual").reset_index()
    b = bud.rename(columns={"budget_month": "month"}).merge(actual, on=["month", "category"], how="left")
    b["actual"] = b["actual"].fillna(0)
    b["variance"] = b["actual"] - b["budget_amount"]
    b["variance_pct"] = (b["variance"] / b["budget_amount"] * 100).round(1)
    b["over_budget"] = b["variance"] > 0
    return b


def forecast_savings(m, steps=3):
    """Linear trend (NumPy polyfit) on monthly savings and expenses."""
    x = np.arange(len(m))
    out = {}
    for col in ("savings", "expense"):
        slope, intercept = np.polyfit(x, m[col].values, 1)
        future = np.arange(len(m), len(m) + steps)
        out[col] = (slope, intercept, slope * future + intercept)
    return out


def detect_anomalies(exp, z=2.5):
    g = exp.groupby("category")["amount"]
    std = g.transform("std").replace(0, np.nan)
    exp = exp.assign(zscore=((exp["amount"] - g.transform("mean")) / std).round(2))
    return exp[exp["zscore"] > z].sort_values("zscore", ascending=False)


# ---------------------------------------------------------------- 4. CHARTS
def chart_income_vs_expense(m):
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(m)); w = .38
    ax.bar(x - w/2, m["income"], w, label="Income", color=GREEN)
    ax.bar(x + w/2, m["expense"], w, label="Expense", color=RED)
    ax.plot(x, m["savings"], "o-", color=BLUE, lw=2, label="Savings")
    ax.set_xticks(x, [d.strftime("%b") for d in m.index])
    ax.set_title("Monthly Income vs Expense vs Savings"); ax.set_ylabel("Amount (₹)")
    ax.legend(); fig.tight_layout(); fig.savefig(CHARTS / "01_income_vs_expense.png"); plt.close(fig)


def chart_category(c):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), gridspec_kw={"width_ratios": [1.2, 1]})
    cs = c.sort_values("total")
    axes[0].barh(cs.index, cs["total"], color=BLUE)
    for i, v in enumerate(cs["total"]):
        axes[0].text(v, i, f" {rupee(v)}", va="center", fontsize=8)
    axes[0].set_title("Total Spend by Category"); axes[0].set_xlabel("₹"); axes[0].grid(axis="y", alpha=0)
    top = c.head(6)
    vals = list(top["total"]) + [c["total"].iloc[6:].sum()]
    labels = list(top.index) + ["Others"]
    axes[1].pie(vals, labels=labels, autopct="%1.0f%%", startangle=90, pctdistance=.8,
                wedgeprops={"width": .45, "edgecolor": "white"})
    axes[1].set_title("Share of Total Spending")
    fig.tight_layout(); fig.savefig(CHARTS / "02_category_spending.png"); plt.close(fig)


def chart_budget_heatmap(b):
    p = b.pivot(index="category", columns="month", values="variance_pct")
    p = p.loc[b.groupby("category")["variance_pct"].mean().sort_values(ascending=False).index]
    fig, ax = plt.subplots(figsize=(11, 6))
    lim = min(100, np.nanmax(np.abs(p.values)))
    im = ax.imshow(p.values, cmap="RdYlGn_r", vmin=-lim, vmax=lim, aspect="auto")
    ax.set_xticks(range(p.shape[1]), [d.strftime("%b") for d in p.columns])
    ax.set_yticks(range(p.shape[0]), p.index); ax.grid(False)
    for i in range(p.shape[0]):
        for j in range(p.shape[1]):
            v = p.values[i, j]; ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7)
    fig.colorbar(im, label="Variance vs budget (%)  — red = overspent")
    ax.set_title("Budget Variance Heatmap (Actual vs Budget, %)")
    fig.tight_layout(); fig.savefig(CHARTS / "03_budget_variance_heatmap.png"); plt.close(fig)


def chart_overruns(b):
    s = b.groupby("category").agg(months_over=("over_budget", "sum"),
                                  total_over=("variance", lambda v: v[v > 0].sum())).sort_values("months_over")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(s.index, s["months_over"], color=RED)
    for i, (mo, to) in enumerate(zip(s["months_over"], s["total_over"])):
        ax.text(mo, i, f" {int(mo)} mo  ({rupee(to)} over)", va="center", fontsize=8)
    ax.set_xlim(0, 14.5); ax.set_xlabel("Months over budget (out of 12)")
    ax.set_title("Budget Overruns by Category"); ax.grid(axis="y", alpha=0)
    fig.tight_layout(); fig.savefig(CHARTS / "04_budget_overruns.png"); plt.close(fig)


def chart_savings_trend(m, fc):
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(m)); labels = [d.strftime("%b") for d in m.index]
    ax.bar(x, m["savings"], color=[GREEN if v >= 0 else RED for v in m["savings"]], alpha=.8, label="Monthly savings")
    ax.plot(x, m["savings_3m_avg"], color=BLUE, lw=2.2, label="3-month rolling avg")
    slope, intercept, future = fc["savings"]
    fx = np.arange(len(m), len(m) + len(future))
    ax.plot(np.r_[x, fx], slope * np.r_[x, fx] + intercept, "--", color=GREY, label=f"Linear trend ({slope:+,.0f}/mo)")
    ax.scatter(fx, future, color=GREY, zorder=3, label="Forecast (next 3 mo)")
    ax.set_xticks(np.r_[x, fx], labels + ["Jan'26", "Feb'26", "Mar'26"][:len(future)], rotation=0)
    ax.axhline(0, color="black", lw=.8)
    ax.set_title("Savings Trend & 3-Month Forecast"); ax.set_ylabel("₹"); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(CHARTS / "05_savings_trend_forecast.png"); plt.close(fig)


def chart_patterns(exp):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    wd = exp.groupby("weekday")["amount"].sum().reindex(order)
    axes[0].bar([d[:3] for d in order], wd.values, color=[BLUE]*5 + [RED]*2)
    axes[0].set_title("Spending by Day of Week"); axes[0].set_ylabel("₹")
    pm = exp.groupby("payment_method")["amount"].sum().sort_values()
    axes[1].barh(pm.index, pm.values, color=BLUE)
    for i, v in enumerate(pm.values):
        axes[1].text(v, i, f" {rupee(v)}", va="center", fontsize=8)
    axes[1].set_title("Spending by Payment Method"); axes[1].grid(axis="y", alpha=0)
    fig.tight_layout(); fig.savefig(CHARTS / "06_spending_patterns.png"); plt.close(fig)


def chart_category_trend(exp, c):
    top = c.head(5).index
    p = exp[exp["category"].isin(top)].pivot_table(index="month", columns="category", values="amount",
                                                   aggfunc="sum", fill_value=0)[top]
    fig, ax = plt.subplots(figsize=(10, 5))
    for col in p.columns:
        ax.plot(p.index.strftime("%b"), p[col], marker="o", label=col)
    ax.set_title("Monthly Trend – Top 5 Spending Categories"); ax.set_ylabel("₹"); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(CHARTS / "07_category_trends.png"); plt.close(fig)


# ---------------------------------------------------------------- 5. INSIGHTS
def write_insights(exp, inc, m, c, b, fc, anomalies):
    tot_inc, tot_exp = m["income"].sum(), m["expense"].sum()
    over = b.groupby("category").agg(months=("over_budget", "sum"), amt=("variance", lambda v: v[v > 0].sum()))
    worst = over.sort_values("amt", ascending=False)
    fixed = c.loc[["Rent", "Utilities", "Subscriptions"], "total"].sum() if {"Rent", "Utilities", "Subscriptions"} <= set(c.index) else np.nan
    weekend = exp[exp["expense_date"].dt.day_of_week >= 5]["amount"].sum()
    budget_total = b["budget_amount"].sum()
    lines = [
        "PERSONAL EXPENSE & BUDGET ANALYSIS - KEY INSIGHTS",
        "=" * 52,
        f"Period                       : {m.index.min():%b %Y} - {m.index.max():%b %Y}",
        f"Total income                 : {rupee(tot_inc)}",
        f"Total expenses               : {rupee(tot_exp)}",
        f"Total savings                : {rupee(tot_inc - tot_exp)}  (overall savings rate {(tot_inc - tot_exp) / tot_inc * 100:.1f}%)",
        f"Average monthly expense      : {rupee(m['expense'].mean())}",
        f"Total budgeted               : {rupee(budget_total)}  | actual {rupee(tot_exp)} ({(tot_exp / budget_total - 1) * 100:+.1f}% vs budget)",
        "",
        f"Highest-spend month          : {m['expense'].idxmax():%B} ({rupee(m['expense'].max())})",
        f"Lowest-spend month           : {m['expense'].idxmin():%B} ({rupee(m['expense'].min())})",
        f"Best savings month           : {m['savings'].idxmax():%B} ({rupee(m['savings'].max())}, {m['savings_rate_pct'].max():.1f}%)",
        f"Worst savings month          : {m['savings'].idxmin():%B} ({rupee(m['savings'].min())}, {m['savings_rate_pct'].min():.1f}%)",
        f"Months with negative savings : {int((m['savings'] < 0).sum())}",
        "",
        f"Top 3 categories             : " + ", ".join(f"{k} ({v:.0f}%)" for k, v in c['share_pct'].head(3).items()),
        f"Fixed costs (rent+util+subs) : {rupee(fixed)} = {fixed / tot_exp * 100:.0f}% of spending",
        f"Weekend spending share       : {weekend / tot_exp * 100:.0f}% of total (2 of 7 days)",
        f"Most used payment method     : {exp.groupby('payment_method')['amount'].sum().idxmax()}",
        "",
        f"Category-months over budget  : {int(b['over_budget'].sum())} of {len(b)} ({b['over_budget'].mean() * 100:.0f}%)",
        "Biggest overrun categories   : " + ", ".join(f"{k} ({int(r.months)} months, {rupee(r.amt)})" for k, r in worst.head(3).iterrows()),
        "Always within budget         : " + (", ".join(over.index[over["months"] == 0]) or "none"),
        "",
        f"Savings trend                : {fc['savings'][0]:+,.0f} INR per month (linear fit)",
        f"Expense trend                : {fc['expense'][0]:+,.0f} INR per month (linear fit)",
        "Savings forecast next 3 mo   : " + ", ".join(rupee(v) for v in fc['savings'][2]),
        "",
        f"Unusually large expenses (z>2.5): {len(anomalies)}",
    ]
    for _, r in anomalies.head(5).iterrows():
        lines.append(f"   {r.expense_date:%d %b %Y}  {r.category:<14} {r.description:<18} {rupee(r.amount)}  (z={r.zscore})")
    lines += ["", "RECOMMENDATIONS",
              "1. Re-base budgets for chronic overrun categories or cut discretionary spend there.",
              "2. Create a sinking fund for seasonal spikes (festive months, summer bills, travel).",
              "3. Automate savings on salary day (pay yourself first) instead of saving what is left.",
              "4. Track credit-card spending separately to avoid hidden overspending.",
              "5. Review anomalies monthly and tag one-off expenses so they do not distort the budget."]
    text = "\n".join(lines)
    (ROOT / "outputs" / "summary.txt").write_text(text, encoding="utf-8")
    print("\n" + text)


# ---------------------------------------------------------------- MAIN
def main():
    exp, inc, bud = clean(*load_data())
    m = monthly_summary(exp, inc)
    c = category_summary(exp)
    b = budget_vs_actual(exp, bud)
    fc = forecast_savings(m)
    anomalies = detect_anomalies(exp)

    m.round(2).to_csv(TABLES / "monthly_summary.csv")
    c.to_csv(TABLES / "category_summary.csv")
    b.to_csv(TABLES / "budget_vs_actual.csv", index=False)
    anomalies.to_csv(TABLES / "anomalies.csv", index=False)

    chart_income_vs_expense(m); chart_category(c); chart_budget_heatmap(b)
    chart_overruns(b); chart_savings_trend(m, fc); chart_patterns(exp); chart_category_trend(exp, c)
    write_insights(exp, inc, m, c, b, fc, anomalies)
    print(f"\nCharts saved to {CHARTS}\nTables saved to {TABLES}")


if __name__ == "__main__":
    main()
