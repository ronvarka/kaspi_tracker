import requests
import time

def insert_data_from_table(product_url, Referer, payload_cityId, payload_id):
    url = "https://kaspi.kz/yml/offer-view/offers/145466647", # product_url
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:160.0) Gecko/20100101 Firefox/160.0",
        "Referer": "https://kaspi.kz/shop/p/apple-iphone-17-256gb-nanosim-esim-chernyi-145466647/?c=710000000", # Referer,
        }
    payload = {
        "cityId" : "710000000", # payload_cityId,
        "id": "145466647", # payload_id,
        "limit": 5,
        "page": 0,
        "sortOption": "PRICE",
    }


    r = requests.post(url, headers=headers, json=payload, timeout=10)
    print(r.status_code)
    print(r.json()["offers"][0])

if __name__ == "__main__":
    insert_data_from_table()
