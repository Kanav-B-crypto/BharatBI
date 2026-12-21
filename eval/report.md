# AI Assistant Evaluation

Model: `openai/gpt-oss-120b`

| Metric | Value |
|---|---|
| Questions | 15 |
| Answer accuracy | 86.7% (13/15) |
| Query execution success rate | 100.0% |
| SQL validity rate (first try) | 100.0% |
| Error recovery success rate | n/a (no first-try errors) |
| Average response time | 2.5s |

| # | Question | Result | Attempts | Time |
|---|---|---|---|---|
| 1 | What is the total revenue? | ✅ | 1 | 2.66s |
| 2 | What is the average order value? | ✅ | 1 | 3.23s |
| 3 | Which product category generated the highest revenue? | ✅ | 1 | 2.85s |
| 4 | What was the total revenue in 2024? | ✅ | 1 | 1.83s |
| 5 | Which 5 states generated the most revenue? | ✅ | 1 | 3.13s |
| 6 | What is the profit margin of the Electronics category? | ✅ | 1 | 1.61s |
| 7 | Who are the top 5 customers by total spend? | ✅ | 1 | 2.71s |
| 8 | How many customers placed more than one order? | ❌ | 1 | 1.67s |
| 9 | What percentage of deliveries were late? | ✅ | 1 | 1.75s |
| 10 | Which shipping method has the highest late delivery rate? | ✅ | 1 | 1.4s |
| 11 | What is the average review rating for late deliveries compared with on-time deliveries? | ✅ | 1 | 2.79s |
| 12 | Which product category has the highest return rate? | ✅ | 1 | 4.77s |
| 13 | Show monthly revenue for 2025. | ✅ | 1 | 1.83s |
| 14 | How many customers are in each RFM segment? | ✅ | 1 | 3.15s |
| 15 | What was the total profit on items sold at a discount of 25% or more? | ❌ | 1 | 2.5s |
