# BharatBI: E-commerce Analytics Platform

An end-to-end analytics project on Indian e-commerce data: 100,000 orders and 25,000 customers from 2023 to 2025.

> The data is **synthetic** (from Kaggle). The findings show the method. They are not facts about the real Indian market.

- [x] **Part 1:** Data pipeline, MySQL star schema and SQL analysis
- [x] **Part 2:** 4-page Power BI dashboard (Summary, Products, Customers, Delivery)
- [x] **Part 3:** AI assistant that turns English questions into SQL

## How it works
```
8 CSV files  ->  Pandas (clean and flag)  ->  MySQL (star schema)  ->  SQL analysis  ->  Power BI
```

## Key findings
| Finding | Result |
|---|---|
| Heavy discounts lose money | Items discounted 25% or more: Rs 36.5 crore revenue, Rs 4.3 crore **loss** |
| Biggest category is barely profitable | Electronics: 50.1% of revenue, 0.6% margin |
| Revenue depends on one product | One smartwatch makes 21.3% of revenue |
| Best customers matter | Champions: 10.8% of customers, 26.4% of revenue |
| Many deliveries are late | 43.4% late. Average rating 3.37 when late, 3.93 when on time (an association, not proof of cause) |

## Data problems found and handled
- Customer spend totals counted cancelled orders, so spend was recalculated from delivered orders.
- 409 returns belonged to orders that were never delivered. They are flagged and left out of return rates.
- 5,433 reviews were dated before delivery. They are flagged and left out of the rating comparison.
- The order spike in late 2025 comes from how the data was generated, so it is not reported as growth.
- Delivery dates are cut off at 31 Dec 2025, so the last 14 days are left out of delivery analysis.
- About 39% of order lines are dated before the product's launch, so launch dates are not used.

## Database
- **Facts:** `fact_orders`, `fact_order_items`, `fact_deliveries`, `fact_returns`, `fact_reviews`
- **Dimensions:** `dim_customer`, `dim_product`, `dim_date`
- **View:** `v_sales` holds delivered sales only, so revenue means the same thing in every query.

Revenue is item revenue of delivered orders, after discount, before tax and shipping. About Rs 2.3 crore of partial refunds on delivered orders is not subtracted.

## Run it
1. Install Python 3.10+ and MySQL Server 8.0+.
2. Download the Kaggle dataset and copy its CSV files into `data/raw`.
3. Copy `.env.example` to `.env` and add your MySQL login.
4. Run:
```
pip install -r requirements.txt
python -m src.load_data
```
5. Run the queries in `sql/`.
6. Open `BharatBI.pbix` in Power BI Desktop to see the dashboard.


## AI assistant
Ask a question in English. An LLM writes the SQL (Groq `openai/gpt-oss-120b` by default, or Gemini, set with `LLM_PROVIDER` in `.env`), a guard allows only one SELECT on known tables, and it runs through a read-only MySQL login with a 5-second limit. Failed queries are sent back to the LLM to fix, up to 2 times.

```
streamlit run app.py
python -m src.ai.evaluate
python -m pytest tests
```

**Evaluation** (15 questions with known answers, model `gemini-3.1-flash-lite`):

| Metric | Result |
|---|---|
| Answer accuracy | 86.7% (13/15) |
| Query execution success | 100% |
| Valid SQL on first try | 100% |
| Average response time | 2.0 s |

Both failures came from choosing the wrong set of orders, not from invalid SQL. Full results: `eval/report.md`.

## Tech
Python, Pandas, SQLAlchemy, MySQL, Power BI, DAX