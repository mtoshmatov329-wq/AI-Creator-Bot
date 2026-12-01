import asyncio
import logging
import os
import secrets

from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    Update,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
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
        "Бот запущен! Здесь будет создание изображений и видео с помощью ИИ.\n"
        "Выбери действие в меню:",
        reply_markup=main_menu(),
    )


@dp.message(Command("help"))
async def help_command(message: Message) -> None:
    await message.answer(
        "Выбери «Создать фото» или «Создать видео». "
        "Модули ИИ-генерации ещё подключаются."
    )


@dp.callback_query(F.data == "help")
async def help_callback(callback: CallbackQuery) -> None:
    await callback.answer()
    if callback.message:
        await callback.message.answer(
            "Генерация фото и видео будет подключена следующим этапом. "
            "Пока меню бота работает."
        )


@dp.callback_query(F.data.in_({"make_photo", "make_video"}))
async def generation_not_ready(callback: CallbackQuery) -> None:
    await callback.answer()
    if callback.message:
        kind = "фото" if callback.data == "make_photo" else "видео"
        await callback.message.answer(
            f"✨ Раздел создания {kind} выбран!\n"
            "Модуль ИИ-генерации пока не подключён."
        )


async def main() -> None:
    token = os.getenv("BOT_TOKEN")
    public_url = os.getenv("RENDER_EXTERNAL_URL")
    port = int(os.getenv("PORT", "10000"))

    if not token:
        raise RuntimeError("Не задана переменная окружения BOT_TOKEN.")
    if not public_url:
        raise RuntimeError(
            "Не задан RENDER_EXTERNAL_URL. Запусти приложение как Render Web Service."
        )

    bot = Bot(token=token)
    webhook_secret = secrets.token_urlsafe(32)
    webhook_url = f"{public_url.rstrip('/')}/telegram"

    async def health(_: web.Request) -> web.Response:
        return web.json_response({"status": "ok", "service": "AI Creator Bot"})

    async def telegram_webhook(request: web.Request) -> web.Response:
        supplied_secret = request.headers.get(
            "X-Telegram-Bot-Api-Secret-Token", ""
        )
        if not secrets.compare_digest(supplied_secret, webhook_secret):
            raise web.HTTPUnauthorized()
        try:
            update = Update.model_validate(await request.json(), context={"bot": bot})
            await dp.feed_update(bot, update)
        except Exception:
            logger.exception("Failed to process Telegram update")
            raise web.HTTPBadRequest(text="Invalid update")
        return web.Response(text="OK")

    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_post("/telegram", telegram_webhook)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=port)

    try:
        await bot.set_webhook(
            webhook_url,
            secret_token=webhook_secret,
            allowed_updates=dp.resolve_used_update_types(),
        )
        await site.start()
        logger.info("AI Creator Bot webhook server started on port %s", port)
        await asyncio.Event().wait()
    finally:
        try:
            await bot.delete_webhook()
        finally:
            await runner.cleanup()
            await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
