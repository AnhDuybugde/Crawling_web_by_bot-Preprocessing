import pandas as pd
import pyodbc
from db2_utils import get_connection, create_table_if_not_exists
from normalize import normalize_for_saving
from inserter import upsert_saving
from config import SAVING_TABLE, SCALED_ENCONDING_TABLE

# ----------------------------
# KẾT NỐI DATABASE
# ----------------------------
conn, cursor = get_connection()
create_table_if_not_exists(cursor)
conn.commit()

# ----------------------------
# Drop bảng nếu tồn tại
# ----------------------------
conn.execute(f"DROP TABLE IF EXISTS {SCALED_ENCONDING_TABLE}")
conn.commit()
print(f"Bảng {SCALED_ENCONDING_TABLE} đã được xóa nếu tồn tại.")

# ----------------------------
# Tạo bảng mới (ví dụ) nếu chưa có hàm tạo riêng
# ----------------------------
create_table_if_not_exists(cursor, table_name=SCALED_ENCONDING_TABLE)
conn.commit()

# ----------------------------
# LẤY DỮ LIỆU MỚI
# ----------------------------
df_saving = pd.read_sql(f"SELECT * FROM {SAVING_TABLE}", conn)
if df_saving.empty:
    print("Không có dữ liệu để xử lý.")
    exit()
print(f"Có {len(df_saving)} bản ghi mới.")

print(df_saving.columns.tolist())

# ----------------------------
# Xử lý dữ liệu ở đây
# ----------------------------
import pandas as pd
from sklearn.preprocessing import StandardScaler, OrdinalEncoder, OneHotEncoder
from sklearn.compose import ColumnTransformer

# Giả sử df_saving là dữ liệu vừa lấy từ DB
df = df_saving.copy()

# Tách nhãn hoặc ID nếu có
if "product_id" in df.columns:
    df = df.drop(columns=["product_id"])

# --- Xác định nhóm cột ---
numeric_features = df.select_dtypes(include=["int64", "float64"]).columns.tolist()

# Loại trừ cột boolean (0/1)
exclude_binary = ["nfcvaf", "jack_support"]
numeric_features = [col for col in numeric_features if col not in exclude_binary and col in df.columns]

# Cột ordinal (đã binning thứ bậc)
ordinal_features = [c for c in ["os", "chipset", "gpu"] if c in df.columns]

# Cột OneHot
onehot_features = [c for c in ["brand"] if c in df.columns]

# --- Bộ biến đổi ---
numeric_transformer = StandardScaler()
ordinal_transformer = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
onehot_transformer = OneHotEncoder(handle_unknown="ignore")

# --- ColumnTransformer ---
preprocessor = ColumnTransformer(
    transformers=[
        ("num", numeric_transformer, numeric_features),
        ("ord", ordinal_transformer, ordinal_features),
        ("ohe", onehot_transformer, onehot_features),
        ("keep_binary", "passthrough", [c for c in exclude_binary if c in df.columns])
    ],
    remainder="drop"
)

# Fit-transform dữ liệu
X_processed = preprocessor.fit_transform(df)


# Ép về dense matrix (dễ debug)
if hasattr(X_processed, "toarray"):
    X_processed = X_processed.toarray()

print("Shape sau khi transform:", X_processed.shape)

# --- Lấy tên cột an toàn ---
try:
    all_cols = preprocessor.get_feature_names_out()
except Exception:
    # Nếu version sklearn cũ hoặc lỗi, tạo tên mặc định
    all_cols = [f"col_{i}" for i in range(X_processed.shape[1])]

# Đảm bảo khớp số cột
if X_processed.shape[1] != len(all_cols):
    print(f"⚠️ Số cột không khớp ({X_processed.shape[1]} ≠ {len(all_cols)}), sẽ dùng tên mặc định.")
    all_cols = [f"col_{i}" for i in range(X_processed.shape[1])]

# Chuyển sang DataFrame
df_scaled_encoding = pd.DataFrame(X_processed, columns=all_cols)

# 👇 Thêm dòng này ở đây, không phải cuối file
print("✅ Dữ liệu sau khi encoding & scaling (5 dòng đầu):")
print(df_scaled_encoding.head())

# ----------------------------
# GHI LÊN BẢNG scaled_encoding
# ----------------------------
# Gắn lại product_id để dùng trong upsert_saving
if "product_id" in df_saving.columns:
    df_scaled_encoding.insert(0, "product_id", df_saving["product_id"].values)
else:
    print("⚠️ Không có cột 'product_id' trong dữ liệu gốc, bỏ qua khi lưu.")

# Gắn lại các cột nhận dạng ban đầu cho việc lưu DB
for col in ['product_id', 'name', 'brand', 'os', 'ram', 'rom', 'battery', 'camera_primary', 'camera_secondary', 'chipset', 'gpu', 'display_size', 'screen', 'sensor', 'watt', 'nfc', 'jack_support', 'price']:
    if col in df_saving.columns and col not in df_scaled_encoding.columns:
        df_scaled_encoding[col] = df_saving[col].values

upsert_saving(cursor, df_scaled_encoding)
conn.commit()

# In kết quả
print(f"✅ Đã xử lý và lưu {len(df_scaled_encoding)} bản ghi vào bảng {SCALED_ENCONDING_TABLE}.")

print("Numeric features:", numeric_features)
print("Ordinal features:", ordinal_features)
print("OneHot features:", onehot_features)

# ----------------------------
# ĐÓNG KẾT NỐI
# ----------------------------
    
cursor.close()
conn.close()
