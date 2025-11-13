"""
ABC–XYZ Analysis for Product Inventory Optimization
---------------------------------------------------
ABC = Phân loại sản phẩm theo DOANH THU đóng góp
XYZ = Phân loại theo ĐỘ ỔN ĐỊNH nhu cầu (biến động theo tháng)

Output:
- abc_xyz_results.csv
- abc_summary.csv
- xyz_summary.csv
"""

import pandas as pd
from sqlalchemy import create_engine
import numpy as np
import os
from datetime import datetime

class ABCXYZAnalyzer:
    def __init__(self, db_connection):
        self.engine = create_engine(db_connection)
        print("✅ Connected to database")

    # --------------------------------------------------------------
    # Load sales + product information
    # --------------------------------------------------------------
    def load_data(self):
        query = """
        SELECT 
            fs.product_key,
            dp.sub_category AS product_name,   -- FIXED HERE
            dp.category,
            dp.sub_category,
            SUM(fs.sales) as sales,
            dd.year_month
        FROM fact_sales fs
        JOIN dim_products dp ON fs.product_key = dp.product_key
        JOIN dim_date dd ON fs.order_date_key = dd.date_key
        GROUP BY fs.product_key, dp.sub_category, dp.category, dd.year_month
        ORDER BY sales DESC
        """
        df = pd.read_sql(query, self.engine)
        print(f"📦 Loaded {len(df)} rows of product sales data")
        return df

    # --------------------------------------------------------------
    # ABC Classification (theo tổng doanh thu)
    # --------------------------------------------------------------
    def compute_abc(self, df_product):
        df = df_product.groupby("product_key")["sales"].sum().reset_index()
        df = df.merge(df_product[["product_key", "product_name"]].drop_duplicates(), on="product_key")

        df = df.sort_values(by="sales", ascending=False)
        df["cum_sales_pct"] = df["sales"].cumsum() / df["sales"].sum()

        def classify(p):
            if p <= 0.80: return "A"
            elif p <= 0.95: return "B"
            return "C"

        df["ABC"] = df["cum_sales_pct"].apply(classify)
        print("🔠 ABC classification completed")

        return df[["product_key", "product_name", "sales", "cum_sales_pct", "ABC"]]

    # --------------------------------------------------------------
    # XYZ Classification (dựa vào độ ổn định nhu cầu)
    # --------------------------------------------------------------
    def compute_xyz(self, df_product):
        # Demand per month
        df_month = df_product.groupby(["product_key", "year_month"])["sales"].sum().reset_index()

        # Compute coefficient of variation (CV = std / mean)
        xyz_df = df_month.groupby("product_key")["sales"].agg(["mean", "std"]).reset_index()
        xyz_df["cv"] = xyz_df["std"] / xyz_df["mean"]

        # Replace NaN (sản phẩm chỉ xuất hiện 1 tháng) → CV = 0
        xyz_df["cv"] = xyz_df["cv"].fillna(0)

        def classify_xyz(cv):
            if cv <= 0.10: return "X"     # rất ổn định
            elif cv <= 0.25: return "Y"  # biến động trung bình
            return "Z"                   # biến động mạnh

        xyz_df["XYZ"] = xyz_df["cv"].apply(classify_xyz)
        print("📊 XYZ classification completed")

        return xyz_df[["product_key", "mean", "std", "cv", "XYZ"]]

    # --------------------------------------------------------------
    # Merge ABC + XYZ → ABC-XYZ Matrix
    # --------------------------------------------------------------
    def merge_abc_xyz(self, abc_df, xyz_df, product_info):
        df = abc_df.merge(xyz_df, on="product_key")
        df = df.merge(product_info, on="product_key")

        df["ABC_XYZ"] = df["ABC"] + df["XYZ"]
        print("🧩 Joined ABC + XYZ classification")

        return df

    # --------------------------------------------------------------
    # Save outputs
    # --------------------------------------------------------------
    def save_output(self, df):
        if not os.path.exists("output"):
            os.makedirs("output")

        timestamp = datetime.now().strftime("%Y%m%d_%H%M")

        df.to_csv(f"output/abc_xyz_results_{timestamp}.csv", index=False, encoding="utf-8-sig")

        # Summary
        abc_summary = df["ABC"].value_counts().reset_index()
        abc_summary.columns = ["ABC", "count"]
        abc_summary.to_csv(f"output/abc_summary_{timestamp}.csv", index=False, encoding="utf-8-sig")

        xyz_summary = df["XYZ"].value_counts().reset_index()
        xyz_summary.columns = ["XYZ", "count"]
        xyz_summary.to_csv(f"output/xyz_summary_{timestamp}.csv", index=False, encoding="utf-8-sig")

        print("💾 Saved ABC–XYZ analysis → output/")
        print(df.head())

    # --------------------------------------------------------------
    # Full Pipeline
    # --------------------------------------------------------------
    def run_full_analysis(self):
        print("="*60)
        print("📦 ABC–XYZ PRODUCT INVENTORY ANALYSIS")
        print("="*60)

        df = self.load_data()

        # Info for merge
        product_info = df[["product_key", "product_name", "category", "sub_category"]].drop_duplicates()

        abc_df = self.compute_abc(df)
        xyz_df = self.compute_xyz(df)

        final_df = self.merge_abc_xyz(abc_df, xyz_df, product_info)

        self.save_output(final_df)

        print("\n🎉 DONE: ABC-XYZ analysis completed!")
        return final_df


# --------------------------------------------------------------
# MAIN
# --------------------------------------------------------------
if __name__ == "__main__":
    DB_CONNECTION = "mysql+pymysql://root:Doquynhnhi1905%40@localhost:3306/sales_analytics"

    analyzer = ABCXYZAnalyzer(DB_CONNECTION)
    analyzer.run_full_analysis()
