"""
Script chia nhỏ dữ liệu theo năm để đẩy dần vào hệ thống
Purpose: Incremental data loading & real-time updates simulation
"""

import pandas as pd
import os
from datetime import datetime
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data_split.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class DataSplitter:
    """
    Class để chia dữ liệu theo năm và tạo file incremental
    """
    
    def __init__(self, input_file):
        """
        Initialize với file CSV đầu vào
        
        Args:
            input_file: Path đến file final_dataset.csv
        """
        self.input_file = input_file
        self.df = None
        self.output_dir = 'data_by_year'
        
    def load_data(self):
        """Load dữ liệu từ CSV"""
        try:
            logger.info(f"Loading data from {self.input_file}")
            
            # Load CSV với parse dates
            self.df = pd.read_csv(
                self.input_file,
                parse_dates=['Order Date'],
                dayfirst=True  # Format DD/MM/YYYY
            )
            
            logger.info(f"✅ Loaded {len(self.df)} rows")
            logger.info(f"Columns: {list(self.df.columns)}")
            
            # Data quality check
            logger.info(f"Date range: {self.df['Order Date'].min()} to {self.df['Order Date'].max()}")
            logger.info(f"Missing values:\n{self.df.isnull().sum()}")
            
            return self.df
            
        except Exception as e:
            logger.error(f"Error loading data: {str(e)}")
            raise
    
    def clean_data(self):
        """Clean và validate dữ liệu"""
        logger.info("Cleaning data...")

        # Remove duplicates
        original_count = len(self.df)
        if 'Order ID' in self.df.columns:
            self.df = self.df.drop_duplicates(subset=['Order ID'])
            logger.info(f"Removed {original_count - len(self.df)} duplicate orders")

        # Handle missing values
        for col in ['Discount', 'Profit', 'Sales']:
            if col in self.df.columns:
                self.df[col] = self.df[col].fillna(0)

        # Rename cột cho thống nhất
        self.df.rename(columns={
            'Customer Name': 'Customer',
            'Sub-Category': 'Sub Category'
        }, inplace=True)

        # Trim text columns
        text_columns = ['Customer', 'Category', 'Sub Category', 'City', 'Region', 'State']
        for col in text_columns:
            if col in self.df.columns:
                self.df[col] = self.df[col].astype(str).str.strip()

        # ✅ Ép kiểu datetime an toàn trước khi dùng .dt
        if 'Order Date' in self.df.columns:
            self.df['Order Date'] = pd.to_datetime(self.df['Order Date'], errors='coerce', dayfirst=True)
            invalid_dates = self.df['Order Date'].isna().sum()
            if invalid_dates > 0:
                logger.warning(f"{invalid_dates} invalid 'Order Date' values found and set to NaT.")
            self.df['Year'] = self.df['Order Date'].dt.year

        # Validate numeric data
        if 'Sales' in self.df.columns and (self.df['Sales'].min() < 0):
            raise ValueError("Sales cannot be negative")
        if 'Discount' in self.df.columns and not self.df['Discount'].between(0, 1).all():
            raise ValueError("Discount must be between 0 and 1")

        logger.info("✅ Data cleaning completed")


        
    def split_by_year(self):
        """Chia dữ liệu theo năm"""
        logger.info("Splitting data by year...")
        
        # Create output directory
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Get unique years
        years = sorted(self.df['Year'].unique())
        logger.info(f"Found years: {years}")
        
        year_files = {}
        
        for year in years:
            # Filter data cho năm cụ thể
            df_year = self.df[self.df['Year'] == year].copy()
            
            # Sort by date
            df_year = df_year.sort_values('Order Date')
            
            # Remove Year column (không cần trong file)
            df_year = df_year.drop('Year', axis=1)
            
            # Save to CSV
            filename = f"{self.output_dir}/sales_data_{year}.csv"
            df_year.to_csv(filename, index=False, encoding='utf-8-sig')
            
            year_files[year] = {
                'filename': filename,
                'rows': len(df_year),
                'sales': df_year['Sales'].sum(),
                'date_range': f"{df_year['Order Date'].min().date()} to {df_year['Order Date'].max().date()}"
            }
            
            logger.info(f"✅ Created {filename}: {len(df_year)} rows, Total Sales: ₹{df_year['Sales'].sum():,.2f}")
        
        return year_files
    
    def split_by_quarter(self):
        """Chia dữ liệu theo quý (cho incremental loading chi tiết hơn)"""
        logger.info("Splitting data by quarter...")
        
        quarter_dir = f"{self.output_dir}/by_quarter"
        os.makedirs(quarter_dir, exist_ok=True)
        
        self.df['Quarter'] = self.df['Order Date'].dt.quarter
        
        quarter_files = []
        
        for year in sorted(self.df['Year'].unique()):
            for quarter in [1, 2, 3, 4]:
                df_quarter = self.df[
                    (self.df['Year'] == year) & 
                    (self.df['Quarter'] == quarter)
                ].copy()
                
                if len(df_quarter) > 0:
                    # Remove helper columns
                    df_quarter = df_quarter.drop(['Year', 'Quarter'], axis=1)
                    
                    filename = f"{quarter_dir}/sales_data_{year}_Q{quarter}.csv"
                    df_quarter.to_csv(filename, index=False, encoding='utf-8-sig')
                    
                    quarter_files.append({
                        'year': year,
                        'quarter': quarter,
                        'filename': filename,
                        'rows': len(df_quarter),
                        'sales': df_quarter['Sales'].sum()
                    })
                    
                    logger.info(f"✅ Created {filename}: {len(df_quarter)} rows")
        
        return quarter_files
    
    def split_by_month(self):
        """Chia dữ liệu theo tháng (cho real-time simulation)"""
        logger.info("Splitting data by month...")
        
        month_dir = f"{self.output_dir}/by_month"
        os.makedirs(month_dir, exist_ok=True)
        
        self.df['YearMonth'] = self.df['Order Date'].dt.to_period('M')
        
        month_files = []
        
        for year_month in sorted(self.df['YearMonth'].unique()):
            df_month = self.df[self.df['YearMonth'] == year_month].copy()
            
            # Remove helper columns
            df_month = df_month.drop(['Year', 'YearMonth'], axis=1)
            
            filename = f"{month_dir}/sales_data_{year_month}.csv"
            df_month.to_csv(filename, index=False, encoding='utf-8-sig')
            
            month_files.append({
                'period': str(year_month),
                'filename': filename,
                'rows': len(df_month),
                'sales': df_month['Sales'].sum()
            })
            
            logger.info(f"✅ Created {filename}: {len(df_month)} rows")
        
        return month_files
    
    def create_data_manifest(self, year_files, quarter_files, month_files):
        """Tạo manifest file để track tất cả data files"""
        manifest = {
            'created_at': datetime.now().isoformat(),
            'source_file': self.input_file,
            'total_rows': len(self.df),
            'date_range': {
                'start': str(self.df['Order Date'].min().date()),
                'end': str(self.df['Order Date'].max().date())
            },
            'yearly_files': year_files,
            'quarterly_files': quarter_files,
            'monthly_files': month_files,
            'summary': {
                'total_years': len(year_files),
                'total_quarters': len(quarter_files),
                'total_months': len(month_files),
                'total_sales': float(self.df['Sales'].sum()),
                'total_profit': float(self.df['Profit'].sum())
            }
        }
        
        # Save manifest
        import json
        manifest_file = f"{self.output_dir}/data_manifest.json"
        with open(manifest_file, 'w', encoding='utf-8') as f:
            import numpy as np

            def convert_json(o):
                if isinstance(o, (np.integer, np.int64)):
                    return int(o)
                if isinstance(o, (np.floating, np.float64)):
                    return float(o)
                if isinstance(o, (pd.Timestamp, datetime)):
                    return o.isoformat()
                return str(o)

            json.dump(manifest, f, indent=2, ensure_ascii=False, default=convert_json)

        
        logger.info(f"✅ Created manifest: {manifest_file}")
        return manifest
    
    def generate_summary_report(self):
        """Tạo summary report"""
        logger.info("Generating summary report...")

        summary = []
        summary.append("="*70)
        summary.append("DATA SPLITTING SUMMARY REPORT")
        summary.append("="*70)
        summary.append(f"\nSource File: {self.input_file}")
        summary.append(f"Total Records: {len(self.df):,}")
        summary.append(f"Date Range: {self.df['Order Date'].min().date()} to {self.df['Order Date'].max().date()}")
        summary.append(f"\nTotal Sales: ₹{self.df['Sales'].sum():,.2f}")
        summary.append(f"Total Profit: ₹{self.df['Profit'].sum():,.2f}")
        summary.append(f"Profit Margin: {(self.df['Profit'].sum() / self.df['Sales'].sum() * 100):.2f}%")

        summary.append("\n" + "-"*70)
        summary.append("BREAKDOWN BY YEAR")
        summary.append("-"*70)

        # ✅ Tự động chọn đúng tên cột khách hàng
        customer_col = 'Customer'
        if 'Customer Name' in self.df.columns:
            customer_col = 'Customer Name'

        year_summary = self.df.groupby('Year').agg({
            'Order ID': 'count',
            'Sales': 'sum',
            'Profit': 'sum',
            customer_col: 'nunique'
        }).round(2)

        for year, row in year_summary.iterrows():
            summary.append(f"\n{year}:")
            summary.append(f"  Orders: {int(row['Order ID']):,}")
            summary.append(f"  Sales: ₹{row['Sales']:,.2f}")
            summary.append(f"  Profit: ₹{row['Profit']:,.2f}")
            summary.append(f"  Unique Customers: {int(row[customer_col])}")

        summary.append("\n" + "="*70)

        report_text = "\n".join(summary)

        report_file = f"{self.output_dir}/summary_report.txt"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_text)

        logger.info(f"✅ Summary report saved: {report_file}")
        print("\n" + report_text)

        return report_text

    
    def run_full_split(self):
        """Chạy toàn bộ quá trình chia dữ liệu"""
        logger.info("="*70)
        logger.info("STARTING DATA SPLITTING PROCESS")
        logger.info("="*70)
        
        # Load data
        self.load_data()
        
        # Clean data
        self.clean_data()
        
        # Split by year
        year_files = self.split_by_year()
        
        # Split by quarter
        quarter_files = self.split_by_quarter()
        
        # Split by month
        month_files = self.split_by_month()
        
        # Create manifest
        manifest = self.create_data_manifest(year_files, quarter_files, month_files)
        
        # Generate summary
        self.generate_summary_report()
        
        logger.info("="*70)
        logger.info("✅ DATA SPLITTING COMPLETED SUCCESSFULLY")
        logger.info("="*70)
        
        return {
            'year_files': year_files,
            'quarter_files': quarter_files,
            'month_files': month_files,
            'manifest': manifest
        }


# =====================================================
# INCREMENTAL LOADER CLASS
# =====================================================

class IncrementalLoader:
    """
    Class để load data incremental vào database
    Simulate real-time data loading
    """
    
    def __init__(self, db_connection_string):
        """
        Initialize với database connection
        
        Args:
            db_connection_string: SQLAlchemy connection string
        """
        from sqlalchemy import create_engine
        self.engine = create_engine(db_connection_string)
        self.data_dir = 'data_by_year'
        
    def load_year_data(self, year, truncate=False):
        """
        Load dữ liệu của một năm vào database
        
        Args:
            year: Năm cần load (2015, 2016, etc.)
            truncate: Xóa dữ liệu cũ trước khi load
        """
        filename = f"{self.data_dir}/sales_data_{year}.csv"
        
        logger.info(f"Loading data for year {year} from {filename}")
        
        try:
            df = pd.read_csv(filename, parse_dates=['Order Date'], dayfirst=True)
            
            if truncate:
                logger.warning(f"Truncating existing data for year {year}")
                # Add truncate logic here
            
            # Transform data (add necessary columns)
            df = self._transform_for_database(df)
            
            # Load to staging table first
            df.to_sql('staging_sales', self.engine, if_exists='replace', index=False)
            logger.info(f"✅ Loaded {len(df)} rows to staging table")
            
            # Then execute stored procedure to move to production tables
            # This will handle dimension lookup and fact insertion
            # self._execute_etl_procedure()
            
            return len(df)
            
        except Exception as e:
            logger.error(f"Error loading data for year {year}: {str(e)}")
            raise
    
    def _transform_for_database(self, df):
        """Transform data to match database schema"""
        # Add date components
        df['Year'] = df['Order Date'].dt.year
        df['Month'] = df['Order Date'].dt.month
        df['Quarter'] = df['Order Date'].dt.quarter
        df['Day'] = df['Order Date'].dt.day
        
        # Create date_key
        df['date_key'] = (df['Year'] * 10000 + df['Month'] * 100 + df['Day'])
        
        return df


# =====================================================
# MAIN EXECUTION
# =====================================================

if __name__ == "__main__":
    # File input
    INPUT_FILE = r"F:\ki_VII\DBM302m\Sales_Analysic\data\final_dataset.csv"
    
    # Initialize splitter
    splitter = DataSplitter(INPUT_FILE)
    
    # Run full split
    result = splitter.run_full_split()
    
    print("\n" + "="*70)
    print("📁 FILES CREATED:")
    print("="*70)
    print(f"\n📂 Yearly files: {len(result['year_files'])} files")
    for year, info in result['year_files'].items():
        print(f"   • {info['filename']} ({info['rows']:,} rows)")
    
    print(f"\n📂 Quarterly files: {len(result['quarter_files'])} files")
    print(f"📂 Monthly files: {len(result['month_files'])} files")
    
    print(f"\n📄 Additional files:")
    print(f"   • data_by_year/data_manifest.json")
    print(f"   • data_by_year/summary_report.txt")
    print(f"   • data_split.log")
    
    print("\n" + "="*70)
    print("✅ All files are ready for incremental loading!")
    print("="*70)
    
    # Example: How to use incremental loader
    print("\n💡 USAGE EXAMPLE:")
    print("-"*70)
    print("""
# To load data incrementally:

from incremental_loader import IncrementalLoader

# Initialize loader
loader = IncrementalLoader('mysql://user:pass@localhost/sales_db')

# Load data year by year (simulating historical data ingestion)
for year in [2015, 2016, 2017, 2018]:
    loader.load_year_data(year)
    print(f"✅ Loaded year {year}")
    time.sleep(5)  # Simulate delay between loads

# Or load monthly for real-time simulation
for month_file in monthly_files:
    loader.load_month_data(month_file)
    time.sleep(60)  # Wait 1 minute between months
    """)
    print("-"*70)