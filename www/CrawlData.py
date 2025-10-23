import requests
import pyodbc
import json
import time
from datetime import datetime

# ------------------------------------------------------------
# ⚙️ CẤU HÌNH KẾT NỐI SQL SERVER
# ------------------------------------------------------------
server = r'localhost\SQLEXPRESS'
database = 'blackmen_restore'
table_name = "phones_track"

# ------------------------------------------------------------
# 🔗 API Cellphones
# ------------------------------------------------------------
url = "https://api.cellphones.com.vn/v2/graphql/query"
headers = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}

province_id = 10
max_pages = 50
category_id = "3"

# ------------------------------------------------------------
# 🧱 KẾT NỐI SQL SERVER
# ------------------------------------------------------------
conn_str = f"Driver={{SQL Server}};Server={server};Database={database};Trusted_Connection=yes;"
conn = pyodbc.connect(conn_str)
cursor = conn.cursor()

# ------------------------------------------------------------
# 🧾 TẠO BẢNG (CÓ THÊM CỘT YEAR THAY CHO VISIBILITY)
# ------------------------------------------------------------
create_table_query = f"""
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='{table_name}' AND xtype='U')
CREATE TABLE {table_name} (
    product_id NVARCHAR(50),
    name NVARCHAR(255),
    manufacturer NVARCHAR(100),
    price FLOAT,
    special_price FLOAT,
    battery NVARCHAR(255),
    camera_primary NVARCHAR(MAX),
    camera_secondary NVARCHAR(MAX),
    chipset NVARCHAR(255),
    display_size NVARCHAR(100),
    gpu NVARCHAR(255),
    memory_internal NVARCHAR(255),
    mobile_display_features NVARCHAR(MAX),
    mobile_type_of_display NVARCHAR(255),
    storage NVARCHAR(255),
    release_date DATETIME NULL,
    year INT NULL,
    nfc NVARCHAR(50),
    jack_support NVARCHAR(50),  
    OS NVARCHAR(255),
    wifi NVARCHAR(255),
    location NVARCHAR(255),
    sensor NVARCHAR(MAX),
    watt NVARCHAR(MAX),
    processed BIT NULL DEFAULT 0
)
"""
cursor.execute(create_table_query)
conn.commit()
print(f"✅ Bảng '{table_name}' đã sẵn sàng (đã thêm cột year thay cho visibility).")

# ------------------------------------------------------------
# 🔁 CÀO DỮ LIỆU
# ------------------------------------------------------------
all_products = []

# Nếu cần, có thể giới hạn vài tỉnh để test nhanh
province_list = {
   1: "Hà Nội",
    2: "Hà Giang",
    3: "Cao Bằng",
    4: "Bắc Kạn",
    5: "Tuyên Quang",
    6: "Lào Cai",
    7: "Điện Biên",
    8: "Lai Châu",
    9: "Sơn La",
    10: "Yên Bái",
    11: "Hoà Bình",
    12: "Thái Nguyên",
    13: "Lạng Sơn",
    14: "Quảng Ninh",
    15: "Đà Nẵng",
    16: "Bắc Giang",
    17: "Phú Thọ",
    18: "Vĩnh Phúc",
    19: "TP.HCM",
    20: "Bắc Ninh",
    21: "Hải Dương",
    22: "Hải Phòng",
    23: "Hưng Yên",
    24: "Thái Bình",
    25: "Hà Nam",
    26: "Nam Định",
    27: "Ninh Bình",
    28: "Thanh Hóa",
    29: "Nghệ An",
    30: "Cần Thơ",
    31: "Hà Tĩnh",
    32: "Quảng Bình",
    33: "Quảng Trị",
    34: "Thừa Thiên Huế",
    35: "Quảng Nam",
    36: "Quảng Ngãi",
    37: "Kon Tum",
    38: "Gia Lai",
    39: "Đắk Lắk",
    40: "Đắk Nông",
    41: "Lâm Đồng",
    42: "Bình Phước",
    43: "Tây Ninh",
    44: "Bình Dương",
    45: "Đồng Nai",
    46: "Bà Rịa - Vũng Tàu",
    47: "Long An",
    48: "Tiền Giang",
    49: "Bến Tre",
    50: "Trà Vinh",
    51: "Vĩnh Long",
    52: "Đồng Tháp",
    53: "An Giang",
    54: "Kiên Giang",
    55: "Cà Mau",
    56: "Bạc Liêu",
    57: "Sóc Trăng",
    58: "Ninh Thuận",
    59: "Bình Thuận",
    60: "Khánh Hòa",
    61: "Phú Yên",
    62: "Bình Định",
    63: "Quảng Nam"
}

for province_id, province_name in province_list.items():
    print(f"\n🏙️ Đang lấy dữ liệu cho {province_name} (ID = {province_id})")

    for page in range(1, max_pages + 1):
        print(f"   📄 Trang {page}...")

        payload = {
            "query": f"""
            query GetProductsByCateId{{
                products(
                    filter: {{
                        static: {{
                            categories: ["3"],
                            province_id: {province_id},
                            stock: {{
                                from: 0
                            }},
                            stock_available_id: [46, 56, 152, 4920],
                            filter_price: {{from: 0, to: 63990000}}
                        }},
                        dynamic: {{}}
                    }},
                    page: {page},
                    size: 20,
                    sort: [{{view: desc}}]
                ){{
                    general{{
                        product_id
                        name
                        manufacturer
                        attributes
                        sku
                        url_key
                        categories{{
                            categoryId
                            name
                        }}
                        review{{
                            total_count
                            average_rating
                        }}
                    }},
                    filterable{{
                        price
                        special_price
                        is_installment
                        stock_available_id
                        promotion_information
                        flash_sale_types
                    }}
                }}
            }}
            """,
            "variables": {}
        }

        try:
            res = requests.post(url, headers=headers, json=payload)
            if res.status_code != 200:
                print(f"   ❌ HTTP {res.status_code}, bỏ qua {province_name}.")
                break

            data = res.json()
            products = data.get("data", {}).get("products", [])
            if not products:
                print(f"   ⚠️ Trang {page} không có dữ liệu, dừng lại.")
                break

            for p in products:
                p["province_id"] = province_id
                p["province_name"] = province_name

            all_products.extend(products)
            print(f"   ✅ Lấy xong trang {page}, tổng cộng {len(all_products)} sản phẩm.")
            time.sleep(1)

        except Exception as e:
            print(f"   ⚠️ Lỗi khi lấy dữ liệu: {e}")
            break

print(f"\n🎯 Hoàn tất! Tổng cộng {len(all_products)} sản phẩm lấy được.")


# ------------------------------------------------------------
# 💾 GHI DỮ LIỆU VÀO SQL SERVER
# ------------------------------------------------------------
insert_query = f"""
INSERT INTO {table_name} (
    product_id, name, manufacturer, price, special_price,
    battery, camera_primary, camera_secondary, chipset,
    display_size, gpu, memory_internal, mobile_display_features,
    mobile_type_of_display, storage, release_date, year,
    nfc, jack_support, OS, wifi, sensor, watt, processed
)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

print("\n🚀 Đang ghi dữ liệu vào SQL Server...")

for p in all_products:
    general = p.get("general", {})
    filterable = p.get("filterable", {})

    attrs_raw = general.get("attributes")
    attrs = {}
    if isinstance(attrs_raw, str):
        try:
            attrs = json.loads(attrs_raw)
        except:
            pass
    elif isinstance(attrs_raw, dict):
        attrs = attrs_raw

    def pick(*keys):
        for k in keys:
            if k in attrs:
                return attrs[k]
        return None

    # 🧩 Xử lý hệ điều hành
    os_name = pick("operating_system", "mobile_os_filter")
    os_version = pick("os_version")
    os_value = f"{os_name} {os_version}".strip() if os_name else os_version

    # 🕓 Xử lý ngày và năm phát hành
    release_raw = pick("release_date", "visibility_date", "ra_mat", "ngay_ra_mat")
    release_date = None
    year = None
    if release_raw:
        try:
            release_date = datetime.strptime(release_raw[:10], "%Y-%m-%d")
            year = release_date.year
        except:
            try:
                # Nếu chỉ có năm
                year = int(release_raw.strip()[:4])
            except:
                year = None

    cursor.execute(insert_query, (
        general.get("product_id"),
        general.get("name"),
        general.get("manufacturer"),
        filterable.get("price"),
        filterable.get("special_price"),
        pick("battery", "pin"),
        pick("camera_primary", "camera", "camera_chinh"),
        pick("camera_secondary", "camera_phu", "camera_truoc"),
        pick("chipset", "cpu", "chip"),
        pick("display_size", "man_hinh", "screen_size"),
        pick("gpu"),
        pick("memory_internal", "ram"),
        pick("mobile_display_features", "display_features"),
        pick("mobile_type_of_display", "display_type"),
        pick("storage", "rom", "bo_nho_trong"),
        release_date,
        year,
        pick("mobile_nfc", "nfc"),
        pick("mobile_jack_tai_nghe", "jack_support", "jack_3.5mm"),
        os_value,
        pick("wlan", "wifi"),
        pick("mobile_cam_bien", "sensor"),
        pick("mobile_cong_nghe_sac", "sac", "watt"),
        0
    ))

conn.commit()
conn.close()

print(f"🎉 Hoàn tất! Đã lưu {len(all_products)} sản phẩm vào bảng '{table_name}'.")
