"""
Market Basket Analysis
Phân tích sản phẩm thường được mua cùng nhau
Sử dụng Apriori Algorithm và Association Rules
"""

import pandas as pd
import numpy as np
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder
from sqlalchemy import create_engine
import warnings
warnings.filterwarnings('ignore')


class MarketBasketAnalyzer:
    """
    Market Basket Analysis using Apriori Algorithm
    """

    def __init__(self, db_connection):
        """
        Initialize with database connection
        """
        self.engine = create_engine(db_connection)
        print("✅ Connected to database")

    def get_transaction_data(self):
        """
        Get transaction data from database
        Returns list of transactions (each transaction is a list of products)
        """
        query = """
        SELECT 
            fs.order_id,
            dp.sub_category AS product
        FROM fact_sales fs
        JOIN dim_products dp 
            ON fs.product_key = dp.product_key
        WHERE dp.sub_category IS NOT NULL
        ORDER BY fs.order_id;
        """

        df = pd.read_sql(query, self.engine)

        if df.empty:
            raise ValueError("⚠️ No transaction data found in fact_sales or dim_products.")

        # Group by order_id to create transactions
        transactions = df.groupby('order_id')['product'].apply(list).tolist()

        print(f"📦 Loaded {len(transactions)} transactions")
        print(f"📊 Total unique products: {df['product'].nunique()}")
        return transactions

    def create_basket_matrix(self, transactions):
        """
        Create one-hot encoded basket matrix
        """
        te = TransactionEncoder()
        te_ary = te.fit(transactions).transform(transactions)
        df_basket = pd.DataFrame(te_ary, columns=te.columns_)
        print(f"🔢 Basket matrix shape: {df_basket.shape}")
        return df_basket

    def find_frequent_itemsets(self, df_basket, min_support=0.01):
        """
        Find frequent itemsets using Apriori
        """
        print(f"\n🔍 Finding frequent itemsets (min_support={min_support})...")
        frequent_itemsets = apriori(df_basket, min_support=min_support, use_colnames=True, max_len=3)
        frequent_itemsets['length'] = frequent_itemsets['itemsets'].apply(len)
        print(f"✅ Found {len(frequent_itemsets)} frequent itemsets")
        return frequent_itemsets

    def generate_association_rules(self, frequent_itemsets, metric='lift', min_threshold=1.0):
        """
        Generate association rules
        """
        print(f"\n📋 Generating association rules (metric={metric}, min_threshold={min_threshold})...")
        rules = association_rules(frequent_itemsets, metric=metric, min_threshold=min_threshold)
        rules['antecedents_str'] = rules['antecedents'].apply(lambda x: ', '.join(list(x)))
        rules['consequents_str'] = rules['consequents'].apply(lambda x: ', '.join(list(x)))
        print(f"✅ Generated {len(rules)} association rules")
        return rules

    def get_top_associations(self, rules, top_n=20, sort_by='lift'):
        """
        Get top-N associations
        """
        top_rules = rules.sort_values(by=sort_by, ascending=False).head(top_n)
        result = top_rules[[
            'antecedents_str',
            'consequents_str',
            'support',
            'confidence',
            'lift'
        ]].copy()

        result.columns = ['Sản phẩm A', 'Thường mua kèm', 'Support', 'Confidence', 'Lift']
        result['Support'] = (result['Support'] * 100).round(2).astype(str) + '%'
        result['Confidence'] = (result['Confidence'] * 100).round(2).astype(str) + '%'
        result['Lift'] = result['Lift'].round(2)
        return result

    def analyze_category_associations(self):
        """
        Analyze associations at category level
        """
        query = """
        SELECT 
            fs.order_id,
            dp.category AS product
        FROM fact_sales fs
        JOIN dim_products dp 
            ON fs.product_key = dp.product_key
        WHERE dp.category IS NOT NULL
        ORDER BY fs.order_id;
        """

        df = pd.read_sql(query, self.engine)
        transactions = df.groupby('order_id')['product'].apply(list).tolist()

        df_basket = self.create_basket_matrix(transactions)
        frequent_itemsets = self.find_frequent_itemsets(df_basket, min_support=0.05)
        rules = self.generate_association_rules(frequent_itemsets, metric='lift', min_threshold=1.2)
        return self.get_top_associations(rules, top_n=10)

    def run_full_analysis(self, output_csv='basket_analysis_results.csv'):
        """
        Run complete Market Basket Analysis
        """
        print("="*60)
        print("🛒 MARKET BASKET ANALYSIS")
        print("="*60)

        transactions = self.get_transaction_data()
        df_basket = self.create_basket_matrix(transactions)
        frequent_itemsets = self.find_frequent_itemsets(df_basket, min_support=0.01)
        rules = self.generate_association_rules(frequent_itemsets, metric='lift', min_threshold=1.0)
        top_associations = self.get_top_associations(rules, top_n=20, sort_by='lift')

        print("\n" + "="*60)
        print("🏆 TOP 20 PRODUCT ASSOCIATIONS")
        print("="*60)
        print(top_associations.to_string(index=False))

        top_associations.to_csv(output_csv, index=False, encoding='utf-8-sig')
        print(f"\n💾 Results saved to {output_csv}")

        print("\n" + "="*60)
        print("📦 CATEGORY LEVEL ASSOCIATIONS")
        print("="*60)
        category_associations = self.analyze_category_associations()
        print(category_associations.to_string(index=False))

        return top_associations, rules


# =====================================================
# SQL Queries for Basket Analysis (for verification)
# =====================================================

def create_basket_analysis_queries():
    """
    SQL helper queries for cross-validation in MySQL
    """
    queries = {
        "products_bought_together": """
        WITH order_products AS (
            SELECT 
                fs1.order_id,
                dp1.sub_category AS product_1,
                dp2.sub_category AS product_2
            FROM fact_sales fs1
            JOIN fact_sales fs2 
                ON fs1.order_id = fs2.order_id 
                AND fs1.product_key < fs2.product_key
            JOIN dim_products dp1 ON fs1.product_key = dp1.product_key
            JOIN dim_products dp2 ON fs2.product_key = dp2.product_key
        )
        SELECT 
            product_1,
            product_2,
            COUNT(*) AS frequency,
            ROUND(COUNT(*) * 100.0 / (SELECT COUNT(DISTINCT order_id) FROM fact_sales), 2) AS support_pct
        FROM order_products
        GROUP BY product_1, product_2
        HAVING COUNT(*) >= 10
        ORDER BY frequency DESC
        LIMIT 50;
        """,

        "category_combinations": """
        WITH category_pairs AS (
            SELECT 
                fs1.order_id,
                dp1.category AS category_1,
                dp2.category AS category_2
            FROM fact_sales fs1
            JOIN fact_sales fs2 
                ON fs1.order_id = fs2.order_id 
                AND fs1.product_key < fs2.product_key
            JOIN dim_products dp1 ON fs1.product_key = dp1.product_key
            JOIN dim_products dp2 ON fs2.product_key = dp2.product_key
            WHERE dp1.category != dp2.category
        )
        SELECT 
            category_1,
            category_2,
            COUNT(*) AS frequency,
            ROUND(COUNT(*) * 100.0 / (SELECT COUNT(DISTINCT order_id) FROM fact_sales), 2) AS support_pct
        FROM category_pairs
        GROUP BY category_1, category_2
        ORDER BY frequency DESC;
        """,

        "popular_bundles": """
        SELECT 
            fs.order_id,
            GROUP_CONCAT(DISTINCT dp.sub_category ORDER BY dp.sub_category) AS product_bundle,
            COUNT(DISTINCT dp.sub_category) AS items_in_bundle,
            SUM(fs.sales_amount) AS bundle_value
        FROM fact_sales fs
        JOIN dim_products dp ON fs.product_key = dp.product_key
        GROUP BY fs.order_id
        HAVING COUNT(DISTINCT dp.sub_category) >= 3
        ORDER BY bundle_value DESC
        LIMIT 100;
        """
    }

    return queries


# =====================================================
# MAIN EXECUTION
# =====================================================

if __name__ == "__main__":
    DB_CONNECTION = 'mysql+pymysql://root:Doquynhnhi1905%40@localhost:3306/sales_analytics'

    analyzer = MarketBasketAnalyzer(DB_CONNECTION)
    top_associations, all_rules = analyzer.run_full_analysis()

    print("\n" + "="*60)
    print("✅ Market Basket Analysis Complete!")
    print("="*60)
    print(f"\n💡 Analyzed {len(all_rules)} association rules.")
    print(f"📈 Top lift score: {all_rules['lift'].max():.2f}")
    print(f"📊 Avg confidence: {(all_rules['confidence'].mean() * 100):.2f}%")

    print("\n🎯 Recommendations:")
    print("1️⃣ Bundle top associated products for cross-selling.")
    print("2️⃣ Place frequently bought-together items close in-store or online.")
    print("3️⃣ Create combo offers for high-lift pairs.")
    print("4️⃣ Use rules to drive personalized recommendations.")
    