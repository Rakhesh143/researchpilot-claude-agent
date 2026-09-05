# SQLite Analytical Workflow

ResearchPilot features real structured data analysis using SQLite instead of asking language models to compute mathematical statistics mentally.

## Ingestion Pipeline
1. **Detection**: Data Analyst Agent identifies structured CSV files (`data/sample_sales.csv`).
2. **Import**: Auto-populates an in-memory SQLite table named `sales`.
3. **Query Generation**: Executes standard SQL aggregate queries:
   ```sql
   SELECT 
       category, 
       COUNT(order_id) as total_orders,
       SUM(quantity) as total_units_sold,
       ROUND(SUM(total_revenue), 2) as category_revenue,
       ROUND(AVG(total_revenue), 2) as avg_order_value
   FROM sales 
   GROUP BY category 
   ORDER BY category_revenue DESC;
   ```
4. **Verification**: Compares calculated totals against category aggregates.
