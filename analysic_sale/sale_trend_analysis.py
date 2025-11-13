"""
Sales Trend Analysis
Author: Your Name
Purpose: Analyze sales trends (daily, monthly, yearly, seasonality)
"""

import pandas as pd
import numpy as np
from sqlalchemy import create_engine
import warnings
warnings.filterwarnings("ignore")


class SalesTrendAnalyzer:
    """
    Analyze sales trends using fact_sales + dim_date
    """

    def __init__(self, db_connection):
        self.engine = create_engine(db_connection)
        print("✅ Connected to database")

    # ---------------------------------------------------
    # LOAD DATA
    # ---------------------------------------------------
    def load_sales_data(self):
        query = """
        SELECT
            fs.order_id,
            fs.sales AS sales_amount,
            fs.profit AS profit_amount,
            fs.discount AS discount_rate,
            fs.discount_amount,
            fs.profit_margin,
            dd.full_date,
            dd.year,
            dd.month,
            dd.year_month,
            dd.day_name
        FROM fact_sales fs
        JOIN dim_date dd ON fs.order_date_key = dd.date_key
        ORDER BY dd.full_date;
        """
        df = pd.read_sql(query, self.engine)

        print(f"📦 Loaded {len(df)} records for trend analysis")
        return df


    # ---------------------------------------------------
    # DAILY TREND
    # ---------------------------------------------------
    def daily_trend(self, df):
        daily = df.groupby("full_date").agg({
            "sales_amount": "sum",
            "profit_amount": "sum",
            "order_id": "count"
        }).reset_index()

        daily.rename(columns={"order_id": "total_orders"}, inplace=True)

        return daily

    # ---------------------------------------------------
    # MONTHLY TREND
    # ---------------------------------------------------
    def monthly_trend(self, df):
        monthly = df.groupby("year_month").agg({
            "sales_amount": "sum",
            "profit_amount": "sum",
            "discount_amount": "sum",
            "order_id": "count"
        }).reset_index()

        monthly["month_number"] = monthly["year_month"].str.slice(5, 7).astype(int)

        # Month-over-Month growth
        monthly["sales_MoM"] = monthly["sales_amount"].pct_change().round(3)
        monthly["profit_MoM"] = monthly["profit_amount"].pct_change().round(3)

        return monthly

    # ---------------------------------------------------
    # YEARLY TREND
    # ---------------------------------------------------
    def yearly_trend(self, df):
        yearly = df.groupby("year").agg({
            "sales_amount": "sum",
            "profit_amount": "sum",
            "discount_amount": "sum",
            "order_id": "count"
        }).reset_index()

        yearly.rename(columns={"order_id": "total_orders"}, inplace=True)

        # Calculate YoY growth
        yearly["YoY_sales"] = yearly["sales_amount"].pct_change().round(3)
        yearly["YoY_profit"] = yearly["profit_amount"].pct_change().round(3)

        return yearly

    # ---------------------------------------------------
    # DAY OF WEEK TREND (SEASONALITY)
    # ---------------------------------------------------
    def weekday_seasonality(self, df):
        weekday = df.groupby("day_name").agg({
            "sales_amount": "sum",
            "order_id": "count"
        }).reset_index()

        weekday.rename(columns={"order_id": "total_orders"}, inplace=True)

        # Ensure correct ordering
        order_map = {
            "Monday": 1, "Tuesday": 2, "Wednesday": 3,
            "Thursday": 4, "Friday": 5, "Saturday": 6, "Sunday": 7
        }
        weekday["order"] = weekday["day_name"].map(order_map)
        weekday = weekday.sort_values("order").drop(columns=["order"])

        return weekday

    # ---------------------------------------------------
    # SAVE RESULTS
    # ---------------------------------------------------
    def save_results(self, df, filename):
        import os
        os.makedirs("output", exist_ok=True)
        df.to_csv(f"output_sale_trend/{filename}", index=False, encoding="utf-8-sig")
        print(f"💾 Saved → output/{filename}")

    # ---------------------------------------------------
    # RUN FULL ANALYSIS
    # ---------------------------------------------------
    def run_full_analysis(self):
        print("=" * 60)
        print("📈 SALES TREND ANALYSIS")
        print("=" * 60)

        df = self.load_sales_data()

        # Daily trend
        daily = self.daily_trend(df)
        print(f"📅 Daily trend rows: {len(daily)}")
        self.save_results(daily, "daily_trend.csv")

        # Monthly trend
        monthly = self.monthly_trend(df)
        print(f"📆 Monthly trend rows: {len(monthly)}")
        self.save_results(monthly, "monthly_trend.csv")

        # Yearly trend
        yearly = self.yearly_trend(df)
        print(f"📅 Yearly trend rows: {len(yearly)}")
        self.save_results(yearly, "yearly_trend.csv")

        # Weekday pattern
        weekday = self.weekday_seasonality(df)
        print("📊 Weekday seasonality pattern:")
        print(weekday)
        self.save_results(weekday, "weekday_seasonality.csv")

        print("\n🎉 DONE: Sales trend analysis completed!")
        return daily, monthly, yearly, weekday


# ---------------------------------------------------
# MAIN RUN
# ---------------------------------------------------
if __name__ == "__main__":
    DB = "mysql+pymysql://root:Doquynhnhi1905%40@localhost:3306/sales_analytics"

    analyzer = SalesTrendAnalyzer(DB)
    analyzer.run_full_analysis()
