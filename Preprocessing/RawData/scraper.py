# src/scraper.py
import requests
from config import URL, HEADERS, CATEGORY_ID, PROVINCE_ID, MAX_PAGES

def fetch_products():
    all_products = []
    for page in range(1, MAX_PAGES + 1):
        print(f"\n📦 Đang lấy trang {page}...")

        payload = {
            "query": f"""
            query GetProductsByCateId($page: Int, $size: Int){{
                products(
                    filter: {{
                        static: {{
                            categories: ["{CATEGORY_ID}"],
                            province_id: {PROVINCE_ID},
                            stock: {{from: 0}}
                        }}
                    }},
                    page: $page,
                    size: $size,
                    sort: [{{view: desc}}]
                ){{
                    general{{ product_id name manufacturer attributes }}
                    filterable{{ price special_price }}
                }}
            }}
            """,
            "variables": {"page": page, "size": 50}
        }

        res = requests.post(URL, headers=HEADERS, json=payload)
        if res.status_code != 200:
            print(f"❌ HTTP Error {res.status_code}")
            break

        data = res.json()
        products = data.get("data", {}).get("products", [])
        if not products:
            print(f"⚠️ Hết dữ liệu ở trang {page}.")
            break

        all_products.extend(products)
        print(f"✅ Lấy xong {len(products)} sản phẩm (tổng {len(all_products)})")

    return all_products
