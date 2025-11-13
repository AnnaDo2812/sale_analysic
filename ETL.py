"""
FULL ETL PIPELINE - Sales Analytics Data Warehouse
Compatible with schema:
staging_sales, dim_customers, dim_locations, dim_products, dim_date,
fact_sales, agg_daily_sales, agg_customer_summary, agg_monthly_category_sales,
agg_product_performance, fact_basket_analysis, vw_*
"""

import pandas as pd
from sqlalchemy import create_engine, text
import logging

# =====================================================
# LOGGING CONFIGURATION
# =====================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("etl_full_pipeline.log"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


class FullSalesETL:
    """
    End-to-End ETL for Sales Analytics DW
    - Extracts from CSV
    - Loads into staging_sales
    - Calls stored procedures to populate dimensions & facts
    - Refreshes all aggregates
    """

    def __init__(self, db_connection_string):
        self.engine = create_engine(db_connection_string)
        logger.info("✅ Database connection established")

    # -------------------------------------------------
    # 1️⃣ EXTRACT
    # -------------------------------------------------
    def extract_csv(self, file_path):
        """Extract raw CSV"""
        try:
            df = pd.read_csv(file_path)
            logger.info(f"📦 Extracted {len(df)} rows from {file_path}")
            return df
        except Exception as e:
            logger.error(f"❌ Error reading CSV: {e}")
            raise

    # -------------------------------------------------
    # 2️⃣ TRANSFORM
    # -------------------------------------------------
    def transform_data(self, df):
        """Clean and standardize data"""
        try:
            logger.info("⚙️ Transforming data...")

            df.columns = [c.strip() for c in df.columns]

            # Standardize date
            df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")
            df = df.dropna(subset=["Order Date"])

            # Strip whitespace
            text_cols = [
                "Customer Name",
                "Category",
                "Sub Category",
                "City",
                "Region",
                "State",
            ]
            for col in text_cols:
                df[col] = df[col].astype(str).str.strip()

            # Fill null numeric values
            df["Discount"] = df["Discount"].fillna(0)
            df["Profit"] = df["Profit"].fillna(0)

            # Derived metrics
            df["Sales"] = df["Sales"].fillna(0)
            df["Cost"] = df["Sales"] - df["Profit"]
            df["Profit Margin"] = df.apply(
                lambda x: round(x["Profit"] / x["Sales"], 4) if x["Sales"] != 0 else 0,
                axis=1,
            )

            # Add product_id
            df["product_id"] = (
                df["Category"].str.replace(" ", "_")
                + "_"
                + df["Sub Category"].str.replace(" ", "_")
            )

            logger.info("✅ Data transformation completed")
            return df

        except Exception as e:
            logger.error(f"❌ Error transforming data: {e}")
            raise

    # -------------------------------------------------
    # 3️⃣ LOAD TO STAGING
    # -------------------------------------------------
    def load_staging(self, df):
        """
        Load clean data into staging_sales table
        Columns expected in your MySQL schema:
        (order_id, order_date, customer, city, state, region, category, sub_category,
         sales, discount, profit, is_processed, error_message)
        """
        try:
            logger.info("🚀 Loading data into staging_sales...")

            # Map to staging schema
            staging_df = pd.DataFrame()
            staging_df["order_id"] = df["Order ID"]
            staging_df["order_date"] = df["Order Date"]
            staging_df["customer"] = df["Customer Name"]
            staging_df["city"] = df["City"]
            staging_df["state"] = df["State"]
            staging_df["region"] = df["Region"]
            staging_df["category"] = df["Category"]
            staging_df["sub_category"] = df["Sub Category"]
            staging_df["sales"] = df["Sales"]
            staging_df["discount"] = df["Discount"]
            staging_df["profit"] = df["Profit"]
            staging_df["is_processed"] = 0
            staging_df["error_message"] = None

            # Write to MySQL
            staging_df.to_sql(
                "staging_sales",
                self.engine,
                if_exists="append",
                index=False,
                chunksize=1000,
                method="multi",
            )

            logger.info(f"✅ Loaded {len(staging_df)} records into staging_sales")
        except Exception as e:
            logger.error(f"❌ Error loading staging data: {e}")
            raise

    # -------------------------------------------------
    # 4️⃣ CALL STORED PROCEDURES
    # -------------------------------------------------
    def process_staging_to_fact(self):
        """Call sp_process_staging_sales()"""
        try:
            with self.engine.begin() as conn:
                logger.info("🔄 Calling sp_process_staging_sales() ...")
                conn.execute(text("CALL sp_process_staging_sales();"))
                logger.info("✅ sp_process_staging_sales() executed successfully")
        except Exception as e:
            logger.error(f"❌ Error executing sp_process_staging_sales(): {e}")
            raise

    def refresh_aggregates(self):
        """Call sp_refresh_aggregates()"""
        try:
            with self.engine.begin() as conn:
                logger.info("📊 Calling sp_refresh_aggregates() ...")
                conn.execute(text("CALL sp_refresh_aggregates();"))
                logger.info("✅ Aggregates refreshed successfully")
        except Exception as e:
            logger.error(f"❌ Error executing sp_refresh_aggregates(): {e}")
            raise

    # -------------------------------------------------
    # 5️⃣ RUN FULL PIPELINE
    # -------------------------------------------------
    def run_full_etl(self, file_path):
        """Run full ETL pipeline end-to-end"""
        logger.info("=" * 60)
        logger.info("🚀 STARTING FULL SALES ETL PIPELINE")
        logger.info("=" * 60)

        df = self.extract_csv(file_path)
        df = self.transform_data(df)
        self.load_staging(df)
        self.process_staging_to_fact()
        self.refresh_aggregates()

        logger.info("=" * 60)
        logger.info("🎉 ETL PIPELINE COMPLETED SUCCESSFULLY")
        logger.info("=" * 60)


# =====================================================
# MAIN EXECUTION
# =====================================================
if __name__ == "__main__":
    # ⚙️ Update credentials and file path
    DB_CONNECTION = "mysql+pymysql://root:Doquynhnhi1905%40@localhost:3306/sales_analytics"
    CSV_FILE = r"data\Supermart Grocery Sales - Retail Analytics Dataset.csv"

    etl = FullSalesETL(DB_CONNECTION)
    etl.run_full_etl(CSV_FILE)

    print("\n✅ ETL Process completed! Check etl_full_pipeline.log for details.")
