-- Personal Expense & Budget Analysis : MySQL schema
CREATE DATABASE IF NOT EXISTS expense_tracker;
USE expense_tracker;

DROP TABLE IF EXISTS expenses;
DROP TABLE IF EXISTS budgets;
DROP TABLE IF EXISTS income;
DROP TABLE IF EXISTS categories;

CREATE TABLE categories (
    category_id   INT PRIMARY KEY,
    category_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE expenses (
    expense_id     INT PRIMARY KEY,
    expense_date   DATE NOT NULL,
    category_id    INT NOT NULL,
    description    VARCHAR(100),
    amount         DECIMAL(10,2) NOT NULL CHECK (amount > 0),
    payment_method ENUM('UPI','Credit Card','Debit Card','Cash') NOT NULL,
    FOREIGN KEY (category_id) REFERENCES categories(category_id),
    INDEX idx_exp_date (expense_date),
    INDEX idx_exp_cat (category_id)
);

CREATE TABLE income (
    income_id   INT PRIMARY KEY,
    income_date DATE NOT NULL,
    source      VARCHAR(50) NOT NULL,
    amount      DECIMAL(10,2) NOT NULL CHECK (amount > 0)
);

CREATE TABLE budgets (
    budget_id     INT PRIMARY KEY,
    budget_month  DATE NOT NULL,              -- first day of the month
    category_id   INT NOT NULL,
    budget_amount DECIMAL(10,2) NOT NULL,
    UNIQUE KEY uq_month_cat (budget_month, category_id),
    FOREIGN KEY (category_id) REFERENCES categories(category_id)
);
