import requests
import psycopg
import time

conninfo = "postgresql://postgres:1590@localhost:5432/kaspi_tracker"

def get_info_about_product(request_data):
    for request_product in request_data:
        product_id = request_product[1]
        referer_url = request_product[3]
        payload_cityId = request_product[2]
        
        url = f"https://kaspi.kz/yml/offer-view/offers/{product_id}" # product_url
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:160.0) Gecko/20100101 Firefox/160.0",
            "Referer": referer_url,
            }
        
        payload = {
            "cityId" : payload_cityId,
            "id": product_id,
            "limit": 5,
            "page": 0,
            "sortOption": "PRICE",
        }

        r = requests.post(url, headers=headers, json=payload, timeout=10)
        print(r.status_code)
        print(r.json()["offers"][0])
        time.sleep(2)


def get_data_from_table(conninfo) -> list[tuple]:
    sql = """
          SELECT * FROM products;
"""

    with psycopg.connect(conninfo) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()

if __name__ == "__main__":
    request_data = get_data_from_table(conninfo)
    get_info_about_product(request_data)


