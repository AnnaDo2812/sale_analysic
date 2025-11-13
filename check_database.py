import pandas as pd
import numpy as np
import os
from sqlalchemy import create_engine
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from datetime import datetime

class PlanogramVisualizer:

    def __init__(self, db_connection, output_dir="analysic_sale/output"):
        self.engine = create_engine(db_connection)
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    # -------------------------
    # Load ABC–XYZ classification
    # -------------------------
    def load_abc_xyz(self):

        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        OUTPUT_DIR = os.path.join(BASE_DIR, "analysic_sale/output")

        print(f"📁 Using output folder: {OUTPUT_DIR}")

        if not os.path.exists(OUTPUT_DIR):
            raise Exception(f"❌ OUTPUT folder not found: {OUTPUT_DIR}")

        abc_files = [
            f for f in os.listdir(OUTPUT_DIR)
            if ("abc_xyz" in f.lower() or "abc_xyz_results" in f.lower())
            and f.endswith(".csv")
        ]

        if not abc_files:
            raise Exception("❌ No ABC–XYZ analysis file found. Run ABC–XYZ analysis first.")

        abc_files.sort(reverse=True)
        latest = abc_files[0]

        print(f"📄 Using ABC–XYZ file: {latest}")

        df = pd.read_csv(os.path.join(OUTPUT_DIR, latest))

        # -------------------------------
        # FIX MISSING product_name COLUMN
        # -------------------------------
        if "product_name" not in df.columns:
            if "product_name_x" in df.columns:
                df.rename(columns={"product_name_x": "product_name"}, inplace=True)
            elif "product_name_y" in df.columns:
                df.rename(columns={"product_name_y": "product_name"}, inplace=True)
            else:
                raise Exception("❌ No product_name column found in ABC–XYZ file!")

        # This ensures the final dataframe has a usable product_name column
        df["product_name"] = df["product_name"].fillna("Unknown")

        return df



    # -------------------------
    # Assign shelf position
    # -------------------------
    def assign_shelf_positions(self, df):
        # Order priority by ABC–XYZ
        priority = {
            "AX": 1, "AY": 2, "AZ": 3,
            "BX": 4, "BY": 5, "BZ": 6,
            "CX": 7, "CY": 8, "CZ": 9
        }

        df["priority"] = df["ABC_XYZ"].map(priority)
        df = df.sort_values("priority")

        # Create grid layout
        total_items = len(df)
        columns = 10
        rows = int(np.ceil(total_items / columns))

        positions = []
        idx = 0

        for r in range(rows):
            for c in range(columns):
                if idx < total_items:
                    positions.append((r, c))
                    idx += 1

        df["row"] = [p[0] for p in positions]
        df["col"] = [p[1] for p in positions]

        return df

    # -------------------------
    # Draw a visual planogram
    # -------------------------
    def draw_planogram(self, df):
        fig, ax = plt.subplots(figsize=(18, 10))
        ax.set_title("Store Shelf Planogram (Optimized by ABC–XYZ)", fontsize=18)

        for _, row in df.iterrows():
            x = row["col"]
            y = -row["row"]  # negative for visual top → down

            rect = patches.Rectangle((x, y), 1, 1, linewidth=1,
                                     edgecolor="black", facecolor="#E8E8E8")
            ax.add_patch(rect)

            ax.text(
                x + 0.5, y + 0.5,
                f"{row['product_name']}\n{row['ABC_XYZ']}",
                ha="center", va="center", fontsize=8
            )

        ax.set_xlim(0, df["col"].max() + 1)
        ax.set_ylim(-df["row"].max() - 1, 1)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_aspect("equal")

        filename = f"{self.output_dir}/planogram_{datetime.now().strftime('%Y%m%d_%H%M')}.png"
        plt.savefig(filename, dpi=300, bbox_inches="tight")
        plt.close()

        print(f"🖼️ Saved planogram image → {filename}")

    # -------------------------
    # Save shelf positions to CSV
    # -------------------------
    def export_positions(self, df):
        file = f"{self.output_dir}/planogram_positions_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
        df.to_csv(file, index=False, encoding="utf-8-sig")
        print(f"💾 Saved shelf positions → {file}")

    # -------------------------
    # Run all steps
    # -------------------------
    def run(self):
        print("============================================================")
        print("🗂️ PLANOGRAM VISUALIZER")
        print("============================================================")

        df = self.load_abc_xyz()
        df = self.assign_shelf_positions(df)
        self.draw_planogram(df)
        self.export_positions(df)

        print("\n🎉 DONE: Planogram visualization generated!")

# -------------------------
# Main Execution
# -------------------------
if __name__ == "__main__":
    DB_CONNECTION = "mysql+pymysql://root:Doquynhnhi1905%40@localhost:3306/sales_analytics"

    visualizer = PlanogramVisualizer(DB_CONNECTION)
    visualizer.run()
