import pandas as pd
from datetime import datetime, timedelta

# ==== 1. Đọc file CSV gốc ====
input_path = "sorted_supermart.csv"   # đổi thành đường dẫn file của bạn
df = pd.read_csv(input_path)

# ==== 2. Xác định cột ngày ====
date_col = None
for col in df.columns:
    if 'date' in col.lower():
        date_col = col
        break

if not date_col:
    raise ValueError("Không tìm thấy cột ngày trong file CSV!")

# ==== 3. Xử lý dữ liệu ngày ====
df[date_col] = pd.to_datetime(df[date_col], errors='coerce')

# ==== 4. Điền ngày cho các dòng bị thiếu ====
start_date = datetime(2018, 12, 12)
current_date = start_date
filled_count = 0

# Tổng số dòng trống
missing_indices = df[df[date_col].isna()].index

for i in missing_indices:
    df.loc[i, date_col] = current_date

    filled_count += 1
    # Sau mỗi 100 dòng, tăng sang ngày kế tiếp
    if filled_count % 100 == 0:
        current_date += timedelta(days=1)

# ==== 5. Lưu file kết quả ====
output_path = "data/final_dataset.csv"
df.to_csv(output_path, index=False)
print(f"✅ Hoàn thành! File đã lưu tại: {output_path}")
