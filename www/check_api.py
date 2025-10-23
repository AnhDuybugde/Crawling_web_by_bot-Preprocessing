import requests

url = "https://api.cellphones.com.vn/v2/graphql/query"
headers = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}

max_pages = 5  # số trang muốn thử
category_id = "3"

all_products = []

for page in range(1, max_pages + 1):
    payload = {
        "query": """
        query GetProductsByCateId($page: Int, $size: Int){
            products(
                filter: {static: {categories: ["3"], stock: {from: 0}}},
                page: $page,
                size: $size
            ){
                general {
                    product_id
                    name
                }
            }
        }
        """,
        "variables": {"page": page, "size": 50}  # page phải được định nghĩa trong loop
    }

    res = requests.post(url, headers=headers, json=payload)
    if res.status_code != 200:
        print(f"❌ HTTP Error {res.status_code} ở trang {page}")
        break

    data = res.json()
    products = data.get("data", {}).get("products", [])
    if not products:
        print(f"⚠️ Hết dữ liệu ở trang {page}.")
        break

    all_products.extend(products)
    print(f"✅ Lấy xong {len(products)} sản phẩm ở trang {page} (tổng {len(all_products)})")
