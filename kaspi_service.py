import time
import random
import logging
from logging.handlers import TimedRotatingFileHandler
import re

import requests
import psycopg

import notifier
from config import Config
# CONFIG
CONNINFO = Config.CONN_URL
DEBUG = Config.DEBUG_MODE
PRICE_DROP_THRESHOLD = 0.95
AVG_PRICE_WINDOW = Config.AVG_PRICE_WINDOW

# Needs for save actual price product_id
price_cache = {}

# Logging config
formatter = logging.Formatter(
    fmt="%(asctime)s.%(msecs)03d [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)

console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)

file_handler = TimedRotatingFileHandler(
    "tracker.log",
    when="midnight",
    interval=1,
    backupCount=7,
    encoding="utf-8",
)
file_handler.setFormatter(formatter)
root_logger.addHandler(console_handler)
root_logger.addHandler(file_handler)

logger = logging.getLogger(__name__)

# MAIN func
def process_product(request_data, conn):
    with requests.Session() as session:
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:160.0) Gecko/20100101 Firefox/160.0",
        })
        for request_product in request_data:
            db_product_id = request_product[0]
            product_id = request_product[1]
            referer_url = request_product[3]
            payload_cityId = request_product[2]
            
            url = f"https://kaspi.kz/yml/offer-view/offers/{product_id}" # product_url
            headers = {"Referer": referer_url,}
            
            payload = {
                "cityId": payload_cityId,
                "id": product_id,
                "limit": 5,
                "page": 0,
                "sortOption": "PRICE",
            }
            # init price_cache
            try:
                price_cache[product_id]
            except KeyError:
                price_cache[product_id] = None

            product_price, merchant_name, product_name = get_info_about_product(session, url, headers, payload)
            if any(x is None for x in (product_price, merchant_name, product_name)):
                logger.warning("Не удалось получить данные по товару product_id=%s", product_id)
                write_info_in_price_history(db_product_id, -1, merchant_name, conn)
                time.sleep(random.uniform(0.25, 0.3))
                continue

            is_price_dropped, prev_price = compare_prices(db_product_id, product_id, product_price, conn)
            write_info_in_price_history(db_product_id, product_price, merchant_name, conn)
            if DEBUG:
                print(product_name)
                print(is_price_dropped, product_price, prev_price)
                print(merchant_name)

            price_cache[product_id] = product_price
            time.sleep(random.uniform(0.25, 0.3))

            if is_price_dropped:
                notifier.send_drop_alert(
                    product_name=product_name,
                    old_price=prev_price,
                    new_price=product_price,
                    avg_price=calculate_avg_price(db_product_id, AVG_PRICE_WINDOW, conn),
                    merchant_name=merchant_name,
                    referer_url=referer_url,
                )

# calculate average price (> 0) for 300 last (not include first) records 
def calculate_avg_price(db_product_id, avg_price_window, conn) -> int:
    sql = """
    SELECT AVG(price)
    FROM ( 
        SELECT price 
        FROM price_history
        WHERE product_id = %s AND price > 0
        ORDER BY recorded_at DESC
        LIMIT %s
    OFFSET 1
    );
"""
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (db_product_id, avg_price_window,))
            return int(cur.fetchone()[0])
    except Exception:
        conn.rollback()
        logger.exception("Ошибка подсчета средней цены. product_id= %s", db_product_id)
        return -1

# compare old and new prices
def compare_prices(db_product_id, product_id, new_price, conn) -> tuple[bool, int | None]: 
    # Needs for optimization for SELECT in PostgreSQL
    if price_cache[product_id] == new_price: # if previous price in price_cache equals new price
        return False, new_price
    sql = """
    SELECT price FROM price_history
    WHERE product_id = %s AND price > 0
    ORDER BY recorded_at DESC, id DESC
    LIMIT 1;
"""
# Ignore -1 records (logged when the product is out of stock or request fails)
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (db_product_id,))
            old_price = cur.fetchone()
            if old_price is None:
                return False, None
            if old_price[0] * PRICE_DROP_THRESHOLD > new_price: # Can be old_price[0] - 100 > new_price: for example
                return True, old_price[0]
            return False, old_price[0]
    except Exception:
        logger.exception("Ошибка при чтении последней записи цены товара")
        conn.rollback()
        return False, None

def write_info_in_price_history(db_product_id, product_price, merchant_name, conn):
    sql =  """
    INSERT INTO price_history (product_id, price, merchant_name)
    VALUES (%s, %s, %s);
    """
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (db_product_id, product_price, merchant_name))
        conn.commit()
    except Exception:
        conn.rollback()
        logger.exception("Ошибка при внесении данных в базу данных price_history")

# Sent POST request for get info about product
def get_info_about_product(session, url, headers, payload) -> tuple:
    try:
        r = session.post(url, headers=headers, json=payload, timeout=10)
        product_info_raw = r.json()["offers"][0]
        product_price = product_info_raw["price"]
        merchant_name = product_info_raw["merchantName"]
        product_name = product_info_raw["title"]
        return (int(product_price), merchant_name, product_name)
    except requests.exceptions.ConnectionError as exc:
        if DEBUG:
            logger.warning("Сетевая ошибка при запросе product_id=%s: %s", payload["id"], exc, exc_info=True)
        else:
            logger.warning("Сетевая ошибка при запросе product_id=%s: %s", payload["id"], exc.__class__.__name__)
        return None, "connection_error", None
    except IndexError:
        logger.warning("Товара нет в наличии!")
        return (None, "not_available", None)
    except Exception:
        logger.exception("Ошибка при чтении данных из страницы product_id: %s", payload["id"])
        return (None, None, None)

def get_data_from_table(conn) -> list[tuple]:
    sql = """
          SELECT * FROM products
          WHERE is_active = TRUE;
"""
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()
    except Exception:
         conn.rollback()
         logger.exception("Ошибка при получении данных из таблицы products")
         return []

# Func for add product from product kaspi link
# Example: https://kaspi.kz/shop/p/apple-iphone-17-256gb-nanosim-esim-chernyi-145466647/?c=710000000
def add_product_in_table(referer_url):
    try:
        city_match = re.search(r"[?&]c=(\d+)", referer_url)
        city_id = city_match.group(1) if city_match else "710000000"  # Astana by default
        match = re.search(r"/([^/]+)-(\d+)/?$", referer_url.split("?")[0])
        title = match.group(1).replace("-", " ")
        product_code = match.group(2)
        print(title, product_code)
        sql = """
        INSERT INTO products (product_code, city_id, referer_url, title)
        SELECT %s, %s, %s, %s
        WHERE NOT EXISTS (
            SELECT 1 FROM products WHERE product_code = %s
        );
        """
        with psycopg.connect(CONNINFO) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (product_code, city_id, referer_url, title, product_code))
                logger.info("Товар внесен!")
    except Exception:
        logger.exception("Ошибка при внесении данных в базу данных products")

# Program begin
if __name__ == "__main__":
    logger.info("Программа запущена!")
    print("Введите 1 для запуска основной программы \nВведите 2 для внесения данных о товарах в products")
    answer = input()

    if answer == "1":
        while True:
            try:
                with psycopg.connect(CONNINFO) as conn:
                    logger.info("Круг запущен!")
                    request_data = get_data_from_table(conn)
                    process_product(request_data, conn)
            except Exception:
                logger.exception("Ошибка подключения или работы круга с БД")
                time.sleep(2)

    if answer == "2":
        print("Для выхода из программы введите любой символ")
        while True:
            answer = input("Cсылка:")
            if (
                answer.startswith("https://kaspi.kz") 
                and answer[-9:].isdigit()
                and answer[-12:-9] == "?c="
                ):
                add_product_in_table(answer)
                continue
            break
