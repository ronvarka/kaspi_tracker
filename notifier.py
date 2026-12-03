import logging

import requests
from config import Config

logger = logging.getLogger(__name__)

def send_drop_alert(
        product_name: str,
        old_price: int | float,
        new_price: int | float,
        avg_price: int,
        merchant_name: str,
        referer_url: str,
) -> None:
    if new_price:
        ratio = old_price / new_price
        text = (
            f"На товар {product_name} упала цена!\n\n"
            f"Было: {old_price} Стало {new_price}\n"
            f"Цена упала в {ratio:.2f} раза\n"
            f"Средняя цена товара за последнее время составляет {avg_price}\n\n"
            f"Магазин: {merchant_name}\n\n"
            f"Ссылка на товар: {referer_url}"
        )
        url = f"https://api.telegram.org/bot{Config.BOT_TOKEN}/sendMessage"
        try:
            requests.post(
                url,
                json={
                    "chat_id": Config.CHAT_ID,
                    "text": text,
                },
                timeout=10
            )
        except Exception:
            logger.exception("Не удалось отправить сообщение в бот")
