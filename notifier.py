import asyncio
import logging

from aiogram import Dispatcher, Bot
from aiogram.filters import CommandStart
from aiogram.types import Message

from config import Config

dp = Dispatcher()

@dp.message(CommandStart()) 
async def start(message: Message) -> None:
    await message.answer(f"Hello, {message.from_user.full_name}!")

async def main() -> None:
    bot = Bot(token=Config.BOT_TOKEN)
    await dp.start_polling(bot, handle_signals=False)


def start_bot():
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())