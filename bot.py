import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

logging.basicConfig(level=logging.INFO)
dp = Dispatcher()


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🖼 Создать фото", callback_data="make_photo")],
            [InlineKeyboardButton(text="🎬 Создать видео", callback_data="make_video")],
            [InlineKeyboardButton(text="ℹ️ Помощь", callback_data="help")],
        ]
    )


@dp.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(
        "Привет! 👋 Это AI Creator.\n\n"
        "Здесь будет создание изображений и видео с помощью ИИ.\n"
        "Выбери действие в меню:",
        reply_markup=main_menu(),
    )


@dp.message(Command("help"))
async def help_command(message: Message) -> None:
    await message.answer(
        "Выбери «Создать фото» или «Создать видео».\n"
        "Генерация подключается отдельным сервисом; сейчас меню работает, "
        "а модуль генерации ещё не подключён."
    )


@dp.callback_query(F.data == "help")
async def help_callback(callback: CallbackQuery) -> None:
    await callback.answer()
    if callback.message:
        await callback.message.answer(
            "Генерация фото и видео будет подключена следующим этапом. "
            "Пока работает меню бота."
        )


@dp.callback_query(F.data.in_({"make_photo", "make_video"}))
async def generation_not_ready(callback: CallbackQuery) -> None:
    await callback.answer()
    if callback.message:
        kind = "фото" if callback.data == "make_photo" else "видео"
        await callback.message.answer(
            f"✨ Раздел создания {kind} выбран!\n"
            "Модуль ИИ-генерации пока не подключён. "
            "Я добавлю его после выбора бесплатного сервиса."
        )


async def main() -> None:
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError(
            "Не найден BOT_TOKEN. Добавь токен в переменные окружения хостинга."
        )

    async with Bot(token=token) as bot:
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
