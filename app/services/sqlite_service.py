"""Request-local deterministic sales analysis; no shared writable database."""
from pathlib import Path
from contextlib import closing
import sqlite3

import pandas as pd


class SQLiteDataService:
    """A fresh in-memory database is used for each analysis."""

    def run_sales_analysis(self, csv_file_path: str = "data/sample_sales.csv") -> dict:
        path = Path(csv_file_path)
        if not path.is_file():
            raise FileNotFoundError("Sample dataset does not exist.")
        df = pd.read_csv(path)
        required = {"category", "order_id", "quantity", "total_revenue"}
        if not required.issubset(df.columns) or df.empty:
            raise ValueError("Dataset is empty or missing required sales columns.")
        if df[list(required)].isna().any().any():
            raise ValueError("Dataset contains missing sales values.")
        with closing(sqlite3.connect(":memory:")) as conn:
            df.to_sql("sales", conn, if_exists="replace", index=False)
            def select(query):
                cursor = conn.execute(query)
                rows = [list(row) for row in cursor.fetchall()]
                return {"success": True, "columns": [c[0] for c in cursor.description],
                        "rows": rows, "row_count": len(rows)}
            category = select("""
                SELECT category, COUNT(order_id), SUM(quantity),
                       ROUND(SUM(total_revenue), 2), ROUND(AVG(total_revenue), 2)
                FROM sales GROUP BY category ORDER BY SUM(total_revenue) DESC, category;
            """)
            overall = select("""
                SELECT COUNT(order_id), ROUND(SUM(total_revenue), 2),
                       ROUND(AVG(total_revenue), 2) FROM sales;
            """)
        top = category["rows"][0]
        return {"highest_revenue_category": top[0], "category_revenue": top[3],
                "category_avg_order_value": top[4], "category_breakdown": category,
                "overall_summary": overall}
