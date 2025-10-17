import pandas as pd
from config import TRACK_TABLE
from db_utils import get_connection, create_table_if_not_exists
from price_handle_utils import compute_final_price
from brand_utils import infer_brand
from os_utils import process_os
from ram_utils import process_ram
from rom_utils import process_rom
from battery_utils import process_battery
from camera_utils import process_camera
from chipset_utils import process_chipset
from gpu_utils import process_gpu
from display_size_utils import process_display  
from screen_utils import process_screen
from sensor_utils import process_sensor
from nfc_utils import process_nfc_column 
from jack_support_utils import process_jack_support
from numeric_utils import clean_numeric_column
from normalize import normalize_for_saving
from inserter import upsert_saving

# ----------------------------
# KẾT NỐI DATABASE
# ----------------------------
conn, cursor = get_connection()
create_table_if_not_exists(cursor)
conn.commit()

# ----------------------------
# LẤY DỮ LIỆU MỚI
# ----------------------------
df_track = pd.read_sql(f"SELECT * FROM {TRACK_TABLE} WHERE processed=0 OR processed IS NULL", conn)
if df_track.empty:
    print("🟢 Không có dữ liệu mới để xử lý.")
    exit()
print(f"🟢 Có {len(df_track)} bản ghi mới.")

print(df_track.columns.tolist())

# ----------------------------
# XỬ LÝ GIÁ: ƯU TIÊN SPECIAL_PRICE
# ----------------------------
df_track = compute_final_price(df_track)

# ----------------------------
# CHUẨN HÓA BRAND
# ----------------------------
df_track["manufacturer"] = df_track.apply(infer_brand, axis=1)

# ----------------------------
# XỬ LÝ HỆ ĐIỀU HÀNH (OS)
# ----------------------------
df_track = process_os(df_track)

# ----------------------------
# XỬ LÝ RAM
# ----------------------------
df_track = process_ram(df_track)

# ----------------------------
# XỬ LÝ ROM
# ----------------------------
df_track = process_rom(df_track)

# ----------------------------
# XỬ LÝ BATERY
# ----------------------------
df_track = process_battery(df_track)

# ----------------------------
# XỬ LÝ CAMERA
# ----------------------------
df_track = process_camera(df_track)

# ----------------------------
# XỬ LÝ CHIPSET
# ----------------------------
df_track = process_chipset(df_track)

# ----------------------------
# XỬ LÝ GPU
# ----------------------------
df_track = process_gpu(df_track)

# ----------------------------
# XỬ LÝ DISPLAY_SIZE
# ----------------------------
df_track = process_display(df_track)

# ----------------------------
# XỬ LÝ SCREEN
# ----------------------------
df_track = process_screen(df_track)

# ----------------------------
# XỬ LÝ SENSOR
# ----------------------------
df_track = process_sensor(df_track)

# ----------------------------
# XỬ LÝ NFC
# ----------------------------
df_track = process_nfc_column(df_track)

# ----------------------------
# XỬ LÝ JACK_SUPPORT
# ----------------------------
df_track = process_jack_support(df_track)

# ----------------------------
# Chuẩn hóa numeric
# ----------------------------
df_track = clean_numeric_column(df_track, ["ram","storage","battery","watt","price"])

# ----------------------------
# CHUẨN HÓA DỮ LIỆU TRƯỚC KHI LƯU
# ----------------------------
df_saving = normalize_for_saving(df_track)

# ----------------------------
# GHI LÊN BẢNG SAVING
# ----------------------------
upsert_saving(cursor, df_saving)
conn.commit()

# ----------------------------
# CẬP NHẬT PROCESSED
# ----------------------------
product_ids = tuple(df_track["product_id"])
if product_ids:  # chỉ chạy nếu không rỗng
    placeholders = ",".join(["?"] * len(product_ids))
    sql = f"""
        UPDATE {TRACK_TABLE}
        SET processed = 1
        WHERE product_id IN ({placeholders})
    """
    cursor.execute(sql, product_ids)
    conn.commit()
else:
    print("⚠️ Không có product_id nào để cập nhật processed.")
cursor.close()
conn.close()
