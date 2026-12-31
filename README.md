# EXPENZROL — Personal Finance Management

**TRACK • MANAGE • SAVE**

EXPENZROL is a responsive personal finance web application combining daily income and expense tracking, monthly budgets, an EMI calculator, and loan repayment tracking.

## Features

- Account registration and login with hashed passwords
- Dashboard with monthly income, expenses, balance and recent activity
- Add and delete income/expense transactions
- Category-wise monthly budgets with progress indicators
- EMI calculator using the standard reducing-balance formula
- Loan tracker with EMI amount, tenure and paid-installment progress
- Responsive white and purple interface
- Reusable SVG brand logo and standalone SVG favicon

## Tech stack

- Python 3 and Flask
- SQLite database (zero separate database-server setup)
- HTML, CSS and JavaScript
- Chart.js for dashboard visualisation

## Run locally

1. Install Python 3.10 or later.
2. Open a terminal in this project folder.
3. Create and activate a virtual environment (recommended):

   **Windows**
   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   ```

   **macOS / Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Start the application:
   ```bash
   python app.py
   ```
6. Open `http://127.0.0.1:5000` in your browser and create an account.

The SQLite database file `expenzrol.db` is created automatically on first launch.

## EMI formula

For principal `P`, monthly interest rate `r` (annual rate divided by 12 and 100), and number of monthly instalments `n`:

`EMI = P × r × (1 + r)^n / ((1 + r)^n − 1)`

For a zero-interest loan, EMI is `P / n`.

## Project structure

```text
EXPENZROL/
├── app.py
├── requirements.txt
├── README.md
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── transactions.html
│   ├── budgets.html
│   ├── emi.html
│   └── loans.html
└── static/
    ├── css/style.css
    ├── js/app.js
    └── img/
        ├── logo.svg
        └── icon.svg
```

## Notes before deployment

This is a college mini-project starter, not a production banking system. Before public deployment, set a strong `SECRET_KEY`, disable Flask debug mode, add CSRF protection, configure HTTPS, apply stricter validation/rate limiting, and use a managed database with backups. EMI figures are estimates and do not include lender-specific fees or changing rates.

## GitHub

```bash
git init
git add .
git commit -m "Build EXPENZROL personal finance web app"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/EXPENZROL.git
git push -u origin main
```
