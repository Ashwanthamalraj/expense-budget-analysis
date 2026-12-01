USE expense_tracker;

-- 1. Monthly income, expense, savings and savings rate
SELECT m.month, m.income, m.expense,
       m.income - m.expense                               AS savings,
       ROUND((m.income - m.expense) / m.income * 100, 1)  AS savings_rate_pct
FROM (
    SELECT DATE_FORMAT(d.month_start, '%Y-%m') AS month,
           (SELECT COALESCE(SUM(amount),0) FROM income   WHERE DATE_FORMAT(income_date,'%Y-%m')   = DATE_FORMAT(d.month_start,'%Y-%m')) AS income,
           (SELECT COALESCE(SUM(amount),0) FROM expenses WHERE DATE_FORMAT(expense_date,'%Y-%m') = DATE_FORMAT(d.month_start,'%Y-%m')) AS expense
    FROM (SELECT DISTINCT budget_month AS month_start FROM budgets) d
) m
ORDER BY m.month;

-- 2. Category-wise spending and share of total
SELECT c.category_name,
       ROUND(SUM(e.amount),2) AS total_spent,
       ROUND(SUM(e.amount) / (SELECT SUM(amount) FROM expenses) * 100, 1) AS pct_of_total,
       COUNT(*) AS transactions,
       ROUND(AVG(e.amount),2) AS avg_transaction
FROM expenses e JOIN categories c USING (category_id)
GROUP BY c.category_name
ORDER BY total_spent DESC;

-- 3. Budget vs actual per category & month, with overrun flag
SELECT DATE_FORMAT(b.budget_month,'%Y-%m') AS month,
       c.category_name, b.budget_amount,
       COALESCE(a.actual,0) AS actual,
       COALESCE(a.actual,0) - b.budget_amount AS variance,
       ROUND((COALESCE(a.actual,0) - b.budget_amount) / b.budget_amount * 100, 1) AS variance_pct,
       CASE WHEN COALESCE(a.actual,0) > b.budget_amount THEN 'OVER BUDGET' ELSE 'OK' END AS status
FROM budgets b
JOIN categories c USING (category_id)
LEFT JOIN (SELECT category_id, DATE_FORMAT(expense_date,'%Y-%m-01') AS m, SUM(amount) AS actual
           FROM expenses GROUP BY category_id, m) a
       ON a.category_id = b.category_id AND a.m = b.budget_month
ORDER BY month, variance DESC;

-- 4. Categories most often over budget
SELECT c.category_name, COUNT(*) AS months_over_budget
FROM budgets b
JOIN categories c USING (category_id)
JOIN (SELECT category_id, DATE_FORMAT(expense_date,'%Y-%m-01') AS m, SUM(amount) AS actual
      FROM expenses GROUP BY category_id, m) a
  ON a.category_id = b.category_id AND a.m = b.budget_month
WHERE a.actual > b.budget_amount
GROUP BY c.category_name
ORDER BY months_over_budget DESC;

-- 5. Top 10 single expenses
SELECT e.expense_date, c.category_name, e.description, e.amount
FROM expenses e JOIN categories c USING (category_id)
ORDER BY e.amount DESC LIMIT 10;

-- 6. Spending by payment method
SELECT payment_method, COUNT(*) AS txns, ROUND(SUM(amount),2) AS total
FROM expenses GROUP BY payment_method ORDER BY total DESC;

-- 7. Spending by day of week
SELECT DAYNAME(expense_date) AS weekday, COUNT(*) AS txns, ROUND(SUM(amount),2) AS total
FROM expenses GROUP BY weekday, DAYOFWEEK(expense_date)
ORDER BY DAYOFWEEK(expense_date);

-- 8. Month-over-month change in total expense (window function, MySQL 8+)
SELECT month, total,
       ROUND((total - LAG(total) OVER (ORDER BY month)) / LAG(total) OVER (ORDER BY month) * 100, 1) AS mom_change_pct
FROM (SELECT DATE_FORMAT(expense_date,'%Y-%m') AS month, SUM(amount) AS total
      FROM expenses GROUP BY month) t;
