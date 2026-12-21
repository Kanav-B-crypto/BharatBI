# BharatBI: E-commerce Analytics Platform

**Live AI assistant:** https://bharatbi-assistant.streamlit.app/

An end-to-end analytics project on Indian e-commerce data: 100,000 orders and 25,000 customers from 2023 to 2025.

> The data is **synthetic** (from Kaggle). The findings show the method. They are not facts about the real Indian market.

- [x] **Part 1:** Data pipeline, MySQL star schema and SQL analysis
- [x] **Part 2:** 4-page Power BI dashboard (Summary, Products, Customers, Delivery)
- [x] **Part 3:** AI assistant that turns English questions into SQL, deployed live

## How it works
```
8 CSV files  ->  Pandas (clean and flag)  ->  MySQL (star schema)  ->  SQL analysis  ->  Power BI
                                                   |
                         English question  ->  LLM writes SQL  ->  SQL guard  ->  read-only login  ->  answer + chart
```

## Screenshots

**AI assistant**

![AI assistant](docs/assistant.png)

**Power BI dashboard**

![Summary page](docs/powerbi-summary.png)
![Products page](docs/powerbi-products.png)
![Customers page](docs/powerbi-customers.png)
![Delivery page](docs/powerbi-delivery.png)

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
- **Views:** `v_sales` holds delivered sales only, so revenue means the same thing in every query. `v_rfm` holds one row per customer with RFM scores and segment.

Revenue is item revenue of delivered orders, after discount, before tax and shipping. About Rs 2.3 crore of partial refunds on delivered orders is not subtracted.

## AI assistant
Ask a question in English. An LLM writes the SQL (Groq `openai/gpt-oss-120b` by default, or Gemini, set with `LLM_PROVIDER` in `.env`). Every query then passes three safety layers:

1. **SQL guard** (`src/ai/sql_guard.py`): parses the SQL with sqlglot and allows only one SELECT on known tables. It blocks writes, file access, `SLEEP()` and MySQL executable comments.
2. **Read-only database login**: even if a harmful query got through, the database would refuse it.
3. **Limits**: 5-second query timeout, at most 500 rows, and 20 questions per visitor on the live demo.

Failed queries are sent back to the LLM with the error message, up to 2 times.

**Evaluation** (15 questions with known answers, checked against hand-written SQL):

| Metric | Groq `openai/gpt-oss-120b` | Gemini `gemini-3.1-flash-lite` |
|---|---|---|
| Answer accuracy | 86.7% (13/15) | 86.7% (13/15) |
| Query execution success | 100% | 100% |
| Valid SQL on first try | 100% | 100% |
| Average response time | 2.5 s | 2.0 s |

Every query ran without errors. The misses were wrong answers, not invalid SQL. Full results for the current model: `eval/report.md` and `eval/results.csv`.

## Run it locally
1. Install Python 3.10+ and MySQL Server 8.0+.
2. Download the Kaggle dataset and copy its CSV files into `data/raw`.
3. Copy `.env.example` to `.env` and add your MySQL login and Groq (or Gemini) API key.
4. Load the data:
```
pip install -r requirements.txt
python -m src.load_data
```
5. Run the queries in `sql/` (`06_rfm_view.sql` creates the `v_rfm` view the assistant uses).
6. Create the read-only login with `database/create_reader.sql`.
7. Start the assistant and run the checks:
```
streamlit run app.py
python -m src.ai.evaluate
python -m pytest tests
```
8. Open `BharatBI.pbix` in Power BI Desktop to see the dashboard.

## Deployment
The live demo runs on **Streamlit Community Cloud** with the data in **TiDB Cloud** (MySQL-compatible). For a hosted database, set `DB_SSL=true` and `DB_PORT=4000` in `.env`, and create the read-only login with `database/create_reader_tidb.sql`. Only the read-only login is stored in the cloud app.

## Tech
Python, Pandas, SQLAlchemy, MySQL, TiDB Cloud, Power BI, DAX, Groq, Gemini, sqlglot, Streamlit, Plotly, pytest