"""
Customer Segmentation Analysis
Using RFM + KMeans Clustering
Author: Sales Analytics Team
"""

import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from datetime import datetime
import os

class CustomerSegmentation:
    def __init__(self, db_connection):
        self.engine = create_engine(db_connection)
        print("✅ Connected to database")

    # ------------------------------------------------------------
    # LOAD CUSTOMER SALES DATA
    # ------------------------------------------------------------
    def load_customer_data(self):
        query = """
        SELECT
            dc.customer_key,
            dc.customer_name,
            dl.city,
            dl.region,
            dd.full_date,
            fs.order_id,
            fs.sales,
            fs.profit
        FROM fact_sales fs
        JOIN dim_customers dc ON fs.customer_key = dc.customer_key
        JOIN dim_locations dl ON fs.location_key = dl.location_key
        JOIN dim_date dd ON fs.order_date_key = dd.date_key
        """
        df = pd.read_sql(query, self.engine)

        print(f"📦 Loaded {len(df)} sales rows for customer analysis")
        return df

    # ------------------------------------------------------------
    # CALCULATE RFM METRICS
    # ------------------------------------------------------------
    def compute_rfm(self, df):
        print("📊 Computing RFM metrics...")

        max_date = df["full_date"].max()

        rfm = df.groupby("customer_key").agg({
            "full_date": lambda x: (max_date - x.max()).days,   # Recency
            "order_id": "nunique",                              # Frequency
            "sales": "sum"                                      # Monetary
        }).reset_index()

        rfm.columns = ["customer_key", "Recency", "Frequency", "Monetary"]

        print("✅ RFM calculation completed")
        return rfm

    # ------------------------------------------------------------
    # KMEANS CLUSTERING
    # ------------------------------------------------------------
    def perform_clustering(self, rfm, n_clusters=4):
        print("🤖 Performing KMeans clustering...")

        features = rfm[["Recency", "Frequency", "Monetary"]].copy()

        scaler = StandardScaler()
        scaled_data = scaler.fit_transform(features)

        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        rfm["Cluster"] = kmeans.fit_predict(scaled_data)

        print(f"✅ Clustering completed. Found {n_clusters} customer segments.")
        return rfm

    # ------------------------------------------------------------
    # ENRICH WITH CUSTOMER INFO
    # ------------------------------------------------------------
    def enrich_customer_info(self, rfm):
        query = """
        SELECT customer_key, customer_name, city, region
        FROM dim_customers
        JOIN dim_locations ON 1=1  -- Dummy join, using dim_customers only
        LIMIT 100000
        """
        # Actually, your dim_customers DOES NOT store city, region.
        # We will extract City, Region from fact_sales instead.
        query = """
        SELECT DISTINCT
            fs.customer_key,
            dc.customer_name,
            dl.city,
            dl.region
        FROM fact_sales fs
        JOIN dim_customers dc ON fs.customer_key = dc.customer_key
        JOIN dim_locations dl ON fs.location_key = dl.location_key
        """

        df_info = pd.read_sql(query, self.engine)

        final = rfm.merge(df_info, on="customer_key", how="left")

        return final

    # ------------------------------------------------------------
    # SAVE RESULTS
    # ------------------------------------------------------------
    def save_results(self, df, output_dir="output"):
        os.makedirs(output_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        filename = f"{output_dir}/customer_segments_{timestamp}.csv"

        df.to_csv(filename, index=False, encoding="utf-8-sig")

        print(f"💾 Saved segmentation results → {filename}")

    # ------------------------------------------------------------
    # RUN FULL ANALYSIS
    # ------------------------------------------------------------
    def run_full_analysis(self):
        print("============================================================")
        print("👥 CUSTOMER SEGMENTATION (RFM + KMeans)")
        print("============================================================")

        df = self.load_customer_data()
        rfm = self.compute_rfm(df)
        rfm = self.perform_clustering(rfm, n_clusters=4)
        final = self.enrich_customer_info(rfm)

        # Display sample output
        print("\n🏆 Sample segmented customers:")
        print(final.head(10))

        # Save output
        self.save_results(final)

        print("\n🎉 DONE: Customer segmentation completed!")

# =============================================================
# MAIN EXECUTION
# =============================================================
if __name__ == "__main__":
    DB_CONNECTION = 'mysql+pymysql://root:Doquynhnhi1905%40@localhost:3306/sales_analytics'

    analyzer = CustomerSegmentation(DB_CONNECTION)
    analyzer.run_full_analysis()
