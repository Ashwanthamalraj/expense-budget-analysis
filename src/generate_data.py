"""
Generates a realistic 12-month personal finance dataset (INR) for 2025.
Replace the CSVs in /data with your own real data to analyse your own money.
"""
import numpy as np
import pandas as pd
from pathlib import Path

rng = np.random.default_rng(42)
DATA = Path(__file__).resolve().parents[1] / "data"
DATA.mkdir(exist_ok=True)

# name: (monthly_budget, mean_txn_amount, txns_per_month, description options)
CATS = {
    "Rent":          (12000, 12000, 1,  ["House rent"]),
    "Utilities":     (3000,  1000,  3,  ["Electricity bill", "Internet bill", "Mobile recharge"]),
    "Groceries":     (6000,  650,   8,  ["Supermarket", "Vegetables & fruits", "Milk & dairy"]),
    "Transport":     (2500,  190,   12, ["Fuel", "Bus/metro", "Cab ride"]),
    "Dining Out":    (3000,  450,   6,  ["Restaurant", "Cafe", "Food delivery"]),
    "Entertainment": (1500,  450,   3,  ["Movie", "Gaming", "Concert/Event"]),
    "Shopping":      (3500,  1100,  3,  ["Clothes", "Electronics", "Home items"]),
    "Health":        (1500,  900,   1,  ["Pharmacy", "Doctor visit", "Gym"]),
    "Education":     (2000,  1500,  1,  ["Online course", "Books", "Certification"]),
    "Subscriptions": (800,   215,   3,  ["Streaming", "Music app", "Cloud storage"]),
    "Travel":        (2000,  4000,  1,  ["Train/flight", "Hotel", "Weekend trip"]),
    "Misc":          (1000,  300,   3,  ["Gifts", "Donation", "Other"]),
}
PAYMENTS = ["UPI", "Credit Card", "Debit Card", "Cash"]
PAY_P = [0.50, 0.22, 0.13, 0.15]
FESTIVE = {10: 1.5, 11: 1.4, 12: 1.6, 1: 1.1}      # spending multiplier by month
TRAVEL_PROB = {5: .8, 6: .8, 10: .7, 12: .9}        # travel is seasonal

cat_rows = [(i + 1, n) for i, n in enumerate(CATS)]
cat_id = {n: i for i, n in cat_rows}

expenses, budgets, income = [], [], []
eid = 1
for m in range(1, 13):
    days = pd.Period(f"2025-{m:02d}").days_in_month
    mult = FESTIVE.get(m, 1.0)
    month_start = pd.Timestamp(2025, m, 1)
    for name, (bud, mean, n, descs) in CATS.items():
        b = bud + (500 if name == "Groceries" and m >= 7 else 0)   # budget revised in July
        budgets.append((month_start, cat_id[name], b))

        if name == "Rent":
            amts, dates = [12000.0], [pd.Timestamp(2025, m, 1)]
        elif name == "Subscriptions":
            amts, dates = [199.0, 149.0, 299.0], [pd.Timestamp(2025, m, d) for d in (5, 10, 15)]
        else:
            k = n
            if name == "Health":     k = int(rng.random() < 0.6)
            elif name == "Education": k = int(rng.random() < 0.5)
            elif name == "Travel":    k = int(rng.random() < TRAVEL_PROB.get(m, 0.15))
            else:
                if name in ("Dining Out", "Shopping", "Entertainment"):
                    k = max(1, int(round(k * mult)))
                if n > 3:
                    k += int(rng.integers(-1, 2))
            k = max(k, 0)
            amts = np.clip(rng.normal(mean, mean * 0.45, k), 30, None).round(2)
            if name == "Utilities" and m in (4, 5, 6):
                amts = amts * 1.35                       # summer electricity
            dates = [pd.Timestamp(2025, m, int(d)) for d in rng.integers(1, days + 1, k)]
        for a, d in zip(amts, dates):
            expenses.append((eid, d, cat_id[name], str(rng.choice(descs)), round(float(a), 2),
                             str(rng.choice(PAYMENTS, p=PAY_P))))
            eid += 1

    income.append((len(income) + 1, pd.Timestamp(2025, m, min(28, days)), "Salary", 45000.0))
    if rng.random() < 0.35:
        income.append((len(income) + 1, pd.Timestamp(2025, m, int(rng.integers(5, 25))), "Freelance",
                       float(rng.integers(3, 10) * 1000)))

pd.DataFrame(cat_rows, columns=["category_id", "category_name"]).to_csv(DATA / "categories.csv", index=False)
ex = pd.DataFrame(expenses, columns=["expense_id", "expense_date", "category_id", "description", "amount", "payment_method"])
ex = ex.sort_values("expense_date").reset_index(drop=True)
ex["expense_id"] = range(1, len(ex) + 1)
ex.to_csv(DATA / "expenses.csv", index=False)
pd.DataFrame(income, columns=["income_id", "income_date", "source", "amount"]).to_csv(DATA / "income.csv", index=False)
b = pd.DataFrame(budgets, columns=["budget_month", "category_id", "budget_amount"])
b.insert(0, "budget_id", range(1, len(b) + 1))
b.to_csv(DATA / "budgets.csv", index=False)
print(f"Generated {len(ex)} expenses, {len(income)} income rows, {len(b)} budget rows in {DATA}")
