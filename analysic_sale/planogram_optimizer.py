"""
Planogram Optimizer
Tối ưu bố trí sản phẩm trên kệ dựa theo ABC–XYZ + sales performance
"""

import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime
import os


class PlanogramOptimizer:
    def __init__(self, db_connection):
        self.engine = create_engine(db_connection)
        print("✅ Connected to database")

    # ----------------------------------------------------------------------
    # 1. LOAD DATA (ABC–XYZ + sales performance)
    # ----------------------------------------------------------------------
    def load_data(self):
        print("\n📦 Loading product data...")

        query = """
        SELECT 
            dp.product_key,
            dp.sub_category AS product_name,
            dp.category,
            SUM(fs.sales) as total_sales,
            SUM(fs.profit) as total_profit,
            SUM(fs.discount) as total_discount,
            COUNT(fs.order_id) as total_orders
        FROM fact_sales fs
        JOIN dim_products dp ON fs.product_key = dp.product_key
        GROUP BY dp.product_key, dp.sub_category, dp.category;
        """

        perf = pd.read_sql(query, self.engine)

        # Load ABC–XYZ results
        # Load latest abc_xyz file automatically
        abc_files = [f for f in os.listdir("output") if f.startswith("abc_xyz") and f.endswith(".csv")]

        if not abc_files:
            raise Exception("❌ No ABC–XYZ analysis file found in /output. Please run ABC–XYZ analysis first.")

        # Pick newest file
        abc_files.sort(reverse=True)
        latest_abc = abc_files[0]

        print(f"📄 Using ABC–XYZ file: {latest_abc}")
        abc_xyz = pd.read_csv(f"output/{latest_abc}")


        df = perf.merge(abc_xyz, on="product_key", how="left")
        print(f"📊 Loaded {len(df)} product records")

        return df

    # ----------------------------------------------------------------------
    # 2. COMPUTE SHELF PRIORITY SCORE
    # ----------------------------------------------------------------------
    def compute_priority_score(self, df):
        print("\n🔥 Computing shelf priority scores...")

        # Normalize metrics for scoring
        df["sales_norm"] = df["total_sales"] / df["total_sales"].max()
        df["profit_norm"] = df["total_profit"] / df["total_profit"].max()
        df["orders_norm"] = df["total_orders"] / df["total_orders"].max()

        # Mapping ABC → numeric score
        abc_map = {"A": 3, "B": 2, "C": 1}
        xyz_map = {"X": 3, "Y": 2, "Z": 1}

        df["ABC_score"] = df["ABC"].map(abc_map)
        df["XYZ_score"] = df["XYZ"].map(xyz_map)

        # Combined priority score
        df["priority_score"] = (
            df["sales_norm"] * 0.4 +
            df["profit_norm"] * 0.3 +
            df["orders_norm"] * 0.1 +
            df["ABC_score"] * 0.15 +
            df["XYZ_score"] * 0.05
        )

        return df.sort_values("priority_score", ascending=False)

    # ----------------------------------------------------------------------
    # 3. ASSIGN SHELF LEVEL
    # ----------------------------------------------------------------------
    def assign_shelf_zone(self, df):
        print("\n🗂 Assigning shelf zones...")

        zones = []
        for score in df["priority_score"]:
            if score >= 0.80:
                zones.append("🔥 Hot Zone (Eye-Level)")
            elif score >= 0.60:
                zones.append("✨ Eye-Level Shelf")
            elif score >= 0.40:
                zones.append("👍 Hand-Level Shelf")
            else:
                zones.append("⬇ Bottom Shelf")

        df["Shelf Zone"] = zones
        return df

    # ----------------------------------------------------------------------
    # 4. RECOMMEND PRODUCT PLACEMENT ORDER (Planogram)
    # ----------------------------------------------------------------------
    def generate_planogram(self, df):
        print("\n📄 Generating planogram recommendation...")

        df["Recommended Shelf Position"] = (
            df.groupby("Shelf Zone").cumcount() + 1
        )

        return df

    # ----------------------------------------------------------------------
    # 5. SAVE OUTPUT
    # ----------------------------------------------------------------------
    def save_results(self, df, outdir="output"):
        if not os.path.exists(outdir):
            os.makedirs(outdir)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        filepath = f"{outdir}/planogram_{timestamp}.csv"

        df.to_csv(filepath, index=False, encoding="utf-8-sig")
        print(f"\n💾 Saved planogram → {filepath}")

    # ----------------------------------------------------------------------
    # RUN FULL PIPELINE
    # ----------------------------------------------------------------------
    def run(self):
        print("\n============================================================")
        print("🧩 PLANOGRAM OPTIMIZER")
        print("============================================================")

        df = self.load_data()
        df = self.compute_priority_score(df)
        df = self.assign_shelf_zone(df)
        df = self.generate_planogram(df)
        self.save_results(df)

        print("\n🎉 DONE: Planogram optimization completed!")
        print("You can now upload the CSV into Superset for visualization.")


# ----------------------------------------------------------------------
# MAIN EXECUTION
# ----------------------------------------------------------------------
if __name__ == "__main__":
    DB_CONNECTION = "mysql+pymysql://root:Doquynhnhi1905%40@localhost:3306/sales_analytics"

    optimizer = PlanogramOptimizer(DB_CONNECTION)
    optimizer.run()
