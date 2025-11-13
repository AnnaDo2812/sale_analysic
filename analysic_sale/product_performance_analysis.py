"""
Product Performance Analysis
Analyze product sales, profit, margin, customer reach, and trends.
Works directly with Data Warehouse: fact_sales + dimension tables.

Author: Anna Do
"""

import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime

class ProductPerformanceAnalyzer:

    def __init__(self, db_connection):
        """Initialize analyzer with database connection"""
        self.engine = create_engine(db_connection)
        print("✅ Connected to database")

    # =========================================================
    # 1️⃣ Load core merged dataset from SQL
    # =========================================================
    def load_sales_data(self):
        query = """
        SELECT 
            fs.order_id,
            fs.sales AS sales_amount,
            fs.profit AS profit_amount,
            fs.discount AS discount_amount,
            fs.customer_key,
            fs.product_key,
            dp.category,
            dp.sub_category,
            dp.product_name,
            dd.full_date,
            dd.year,
            dd.month,
            dd.year_month,
            dl.city,
            dl.region
        FROM fact_sales fs
        JOIN dim_products dp ON fs.product_key = dp.product_key
        JOIN dim_date dd ON fs.order_date_key = dd.date_key
        JOIN dim_locations dl ON fs.location_key = dl.location_key
        """
        
        df = pd.read_sql(query, self.engine)
        print(f"📦 Loaded {len(df)} sales records")
        return df


    # =========================================================
    # 2️⃣ Core: product-level performance table
    # =========================================================
    def product_performance(self, df):
        df_prod = df.groupby("sub_category").agg({
            "sales_amount": "sum",
            "profit_amount": "sum",
            "discount_amount": "sum",
            "order_id": "nunique",
            "customer_key": "nunique"
        }).reset_index()

        df_prod["profit_margin"] = (df_prod["profit_amount"] / df_prod["sales_amount"]).round(3)
        df_prod["avg_discount"] = (df_prod["discount_amount"] / df_prod["sales_amount"]).round(3)

        df_prod.columns = [
            "product",
            "total_sales",
            "total_profit",
            "total_discount",
            "total_orders",
            "unique_customers",
            "profit_margin",
            "avg_discount_rate"
        ]

        print("🎯 Product performance calculated")
        return df_prod.sort_values("total_sales", ascending=False)

    # =========================================================
    # 3️⃣ Category performance
    # =========================================================
    def category_performance(self, df):
        df_cat = df.groupby("category").agg({
            "sales_amount": "sum",
            "profit_amount": "sum",
            "order_id": "nunique"
        }).reset_index()

        df_cat["profit_margin"] = (df_cat["profit_amount"] / df_cat["sales_amount"]).round(3)
        return df_cat.sort_values("sales_amount", ascending=False)

    # =========================================================
    # 4️⃣ Monthly Product Trend
    # =========================================================
    def monthly_product_trend(self, df):
        df_trend = df.groupby(["year_month", "sub_category"]).agg({
            "sales_amount": "sum",
            "profit_amount": "sum",
            "order_id": "nunique"
        }).reset_index()

        df_trend.columns = [
            "year_month",
            "product",
            "total_sales",
            "total_profit",
            "total_orders"
        ]
        return df_trend

    # =========================================================
    # 5️⃣ Region vs Product performance
    # =========================================================
    def regional_product_analysis(self, df):
        df_reg = df.groupby(["region", "sub_category"]).agg({
            "sales_amount": "sum",
            "profit_amount": "sum",
            "order_id": "nunique"
        }).reset_index()

        df_reg.columns = [
            "region",
            "product",
            "total_sales",
            "total_profit",
            "total_orders"
        ]
        return df_reg

    # =========================================================
    # 6️⃣ Save as CSV exports
    # =========================================================
    def save_results(self, **dfs):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")

        for name, df in dfs.items():
            output = f"output/{name}_{timestamp}.csv"
            df.to_csv(output, index=False, encoding="utf-8-sig")
            print(f"💾 Saved {name} → {output}")

    # =========================================================
    # 7️⃣ RUN FULL ANALYSIS
    # =========================================================
    def run_full_analysis(self):
        print("="*60)
        print("📊 PRODUCT PERFORMANCE ANALYSIS")
        print("="*60)

        df = self.load_sales_data()

        prod_perf = self.product_performance(df)
        cat_perf = self.category_performance(df)
        trend = self.monthly_product_trend(df)
        region_perf = self.regional_product_analysis(df)

        # Display Insights
        print("\n🏆 Top 5 Best-Selling Products:")
        print(prod_perf.head().to_string(index=False))

        print("\n💡 Top 3 Most Profitable Categories:")
        print(cat_perf.head(3).to_string(index=False))

        # Save all CSVs
        self.save_results(
            product_performance=prod_perf,
            category_performance=cat_perf,
            product_trend=trend,
            regional_product_performance=region_perf
        )

        print("\n🎉 DONE: Product performance analysis completed!")
        return prod_perf, cat_perf, trend, region_perf


# =========================================================
# MAIN EXECUTION
# =========================================================
if __name__ == "__main__":

    DB_CONNECTION = "mysql+pymysql://root:Doquynhnhi1905%40@localhost:3306/sales_analytics"

    analyzer = ProductPerformanceAnalyzer(DB_CONNECTION)
    analyzer.run_full_analysis()
