import os
import sqlite3
import pandas as pd
from typing import Dict, Any, List, Tuple

class SQLiteDataService:
    def __init__(self, db_path: str = "researchpilot_temp.db"):
        self.db_path = db_path

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def import_csv_to_sqlite(self, csv_file_path: str, table_name: str = "sales") -> Dict[str, Any]:
        """
        Detect CSV file, load into pandas DataFrame, and auto-import into SQLite table.
        """
        if not os.path.exists(csv_file_path):
            raise FileNotFoundError(f"CSV dataset file not found at: {csv_file_path}")

        df = pd.read_csv(csv_file_path)
        
        conn = self._get_connection()
        df.to_sql(table_name, conn, if_exists="replace", index=False)
        
        # Extract column schema and data types
        cursor = conn.cursor()
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns_info = [{"cid": col[0], "name": col[1], "type": col[2]} for col in cursor.fetchall()]
        
        conn.close()
        
        return {
            "table_name": table_name,
            "row_count": len(df),
            "columns": columns_info,
            "sample_records": df.head(3).to_dict(orient="records")
        }

    def execute_query(self, sql_query: str) -> Dict[str, Any]:
        """
        Execute an ANSI SQL query against the SQLite database and return formatted columns and rows.
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute(sql_query)
            columns = [description[0] for description in cursor.description] if cursor.description else []
            rows = cursor.fetchall()
            conn.close()
            
            return {
                "success": True,
                "columns": columns,
                "rows": [list(row) for row in rows],
                "row_count": len(rows)
            }
        except Exception as e:
            conn.close()
            return {
                "success": False,
                "error": str(e),
                "columns": [],
                "rows": []
            }

    def run_sales_analysis(self, csv_file_path: str = "data/sample_sales.csv") -> Dict[str, Any]:
        """
        Run canned aggregate SQL analysis (SUM, AVG, COUNT, GROUP BY, ORDER BY) to calculate key revenue metrics.
        """
        self.import_csv_to_sqlite(csv_file_path, table_name="sales")
        
        # 1. Total revenue by category
        query_category = """
            SELECT 
                category, 
                COUNT(order_id) as total_orders,
                SUM(quantity) as total_units_sold,
                ROUND(SUM(total_revenue), 2) as category_revenue,
                ROUND(AVG(total_revenue), 2) as avg_order_value
            FROM sales 
            GROUP BY category 
            ORDER BY category_revenue DESC;
        """
        res_cat = self.execute_query(query_category)
        
        # 2. Overall totals
        query_overall = """
            SELECT 
                COUNT(order_id) as total_orders,
                ROUND(SUM(total_revenue), 2) as grand_total_revenue,
                ROUND(AVG(total_revenue), 2) as overall_avg_order_value
            FROM sales;
        """
        res_overall = self.execute_query(query_overall)
        
        highest_cat = res_cat["rows"][0][0] if res_cat["rows"] else "N/A"
        highest_rev = res_cat["rows"][0][3] if res_cat["rows"] else 0
        avg_aov = res_cat["rows"][0][4] if res_cat["rows"] else 0
        
        return {
            "highest_revenue_category": highest_cat,
            "category_revenue": highest_rev,
            "category_avg_order_value": avg_aov,
            "category_breakdown": res_cat,
            "overall_summary": res_overall
        }
