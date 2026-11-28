import asyncio
import logging

from aiogram import Dispatcher, Bot
from aiogram.filters import CommandStart
from aiogram.types import Message

from config import Config

dp = Dispatcher()

async def send_drop_alert(
        bot: Bot,
        product_name: str,
        old_price: int | float,
        new_price: int | float,
        merchant_name: str,
        referer_url: str,
) -> None:
    if new_price:
        ratio = old_price / new_price
    text = (
        f"На товар {product_name} упала цена\n"
        f"Было: {old_price} Стало {new_price}\n"
        f"Цена упала в {ratio:.2f} раза\n"
        f"Магазин: {merchant_name}\n"
        f"Ссылка на товар: {referer_url}"
    )
    await bot.send_message(
        chat_id=Config.CHAT_ID,
        text=text,
    )

async def main() -> None:
    bot = Bot(token=Config.BOT_TOKEN)
    await dp.start_polling(bot, handle_signals=False)

def start_bot():
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())