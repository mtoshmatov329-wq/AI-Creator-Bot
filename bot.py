
import asyncio
import os
from html import escape

import aiosqlite
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode


# ========== SETTINGS ==========

load_dotenv()

TOKEN = os.getenv("9245719262:AAEPd_DSX0jYLTFl_-c-O7mbDEl6NfidFGU")
ADMIN_ID = int(os.getenv("7960481843", "0"))
DB = "createx.db"

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing. Add it to environment variables.")


# ========== TRANSLATIONS ==========

TEXT = {
    "ru": {
        "welcome": "👋 Добро пожаловать в <b>CreateX AI</b>!\n\nТвоя личная AI-студия. Что создадим сегодня?",
        "language": "🌍 Выбери язык:",
        "language_saved": "✅ Язык сохранён!",
        "photo": "🎨 Создать фото",
        "video": "🎬 Создать видео",
        "music": "🎵 Создать музыку",
        "slides": "📊 Создать презентацию",
        "balance": "💰 Мой баланс",
        "topup": "➕ Пополнить баланс",
        "history": "📜 История",
        "help": "❓ Помощь",
        "back": "⬅️ Назад",
        "size": "Выбери формат изображения:",
        "ratio": "Выбери формат видео:",
        "count": "Выбери количество слайдов:",
        "prompt": "✍️ Напиши описание того, что хочешь создать.",
        "selected": "Выбранный параметр: <b>{}</b>",
        "received": "✅ Запрос сохранён!\n\nГенерация пока не подключена. Для настоящего создания контента нужно настроить AI API.",
        "balance_text": "💰 Твой баланс: <b>{} кредитов</b>",
        "topup_info": "➕ Пополнение баланса пока настраивается.",
        "history_empty": "📜 История пока пуста.",
        "history_title": "📜 Последние запросы:",
        "help_text": "Выбери нужный раздел в меню. Если генерация не работает, значит AI-сервис ещё не подключён.",
        "admin": "⚙️ Админ-панель",
        "stats": "📊 Статистика",
        "admin_title": "⚙️ <b>Админ-панель CreateX AI</b>",
        "stats_text": "👥 Пользователей: {}\n💎 Всего кредитов: {}",
        "admin_only": "⛔ Доступ только для администратора.",
        "main": "🏠 Главное меню",
        "ask_user_id": "Отправь Telegram ID пользователя:",
        "ask_amount": "Теперь отправь количество кредитов для начисления (например, 50).",
        "credit_added": "✅ Начислено {} кредитов пользователю {}.",
        "user_not_found": "❌ Пользователь не найден.",
        "invalid_number": "❌ Введи корректное положительное число.",
        "user_info": "👤 Пользователь: <code>{}</code>\n💰 Баланс: <b>{}</b> кредитов",
        "admin_credit": "💎 Начислить кредиты",
        "cancel": "❌ Отмена",
        "cancelled": "Действие отменено."
    },
    "en": {
        "welcome": "👋 Welcome to <b>CreateX AI</b>!\n\nYour personal AI studio. What would you like to create?",
        "language": "🌍 Choose your language:",
        "language_saved": "✅ Language saved!",
        "photo": "🎨 Create Image",
        "video": "🎬 Create Video",
        "music": "🎵 Create Music",
        "slides": "📊 Create Presentation",
        "balance": "💰 My Balance",
        "topup": "➕ Top Up Balance",
        "history": "📜 History",
        "help": "❓ Help",
        "back": "⬅️ Back",
        "size": "Choose image format:",
        "ratio": "Choose video format:",
        "count": "Choose number of slides:",
        "prompt": "✍️ Describe what you want to create.",
        "selected": "Selected option: <b>{}</b>",
        "received": "✅ Your request has been saved!\n\nGeneration is not connected yet. An AI API must be configured to create real content.",
        "balance_text": "💰 Your balance: <b>{} credits</b>",
        "topup_info": "➕ Balance top-up is not configured yet.",
        "history_empty": "📜 Your history is empty.",
        "history_title": "📜 Recent requests:",
        "help_text": "Choose a section from the menu. If generation is unavailable, the AI service has not been connected yet.",
        "admin": "⚙️ Admin Panel",
        "stats": "📊 Statistics",
        "admin_title": "⚙️ <b>CreateX AI Admin Panel</b>",
        "stats_text": "👥 Users: {}\n💎 Total credits: {}",
        "admin_only": "⛔ Administrator access only.",
        "main": "🏠 Main Menu",
        "ask_user_id": "Send the user's Telegram ID:",
        "ask_amount": "Now send the number of credits to add (for example, 50).",
        "credit_added": "✅ Added {} credits to user {}.",
        "user_not_found": "❌ User not found.",
        "invalid_number": "❌ Enter a valid positive number.",
        "user_info": "👤 User: <code>{}</code>\n💰 Balance: <b>{}</b> credits",
        "admin_credit": "💎 Add credits",
        "cancel": "❌ Cancel",
        "cancelled": "Action cancelled."
    }
}


# ========== DATABASE ==========

async def init_db():
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                language TEXT DEFAULT NULL,
                credits INTEGER DEFAULT 10
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                section TEXT NOT NULL,
                prompt TEXT NOT NULL,
                option TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                operation TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.commit()


async def add_user(user_id):
    async with aiosqlite.connect(DB) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, language, credits) VALUES (?, NULL, 10)",
            (user_id,)
        )
        await db.commit()


async def get_user(user_id):
    async with aiosqlite.connect(DB) as db:
        async with db.execute(
            "SELECT language, credits FROM users WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            return await cursor.fetchone()


async def set_language(user_id, language):
    async with aiosqlite.connect(DB) as db:
        await db.execute(
            "UPDATE users SET language = ? WHERE user_id = ?",
            (language, user_id)
        )
        await db.commit()


async def save_request(user_id, section, prompt, option):
    async with aiosqlite.connect(DB) as db:
        await db.execute(
            "INSERT INTO history (user_id, section, prompt, option) VALUES (?, ?, ?, ?)",
            (user_id, section, prompt, option)
        )
        await db.commit()


async def add_credits(user_id, amount):
    async with aiosqlite.connect(DB) as db:
        await db.execute(
            "UPDATE users SET credits = credits + ? WHERE user_id = ?",
            (amount, user_id)
        )
        await db.execute(
            "INSERT INTO transactions (user_id, amount, operation) VALUES (?, ?, ?)",
            (user_id, amount, "admin_adjustment")
        )
        await db.commit()


# ========== STATES ==========

class CreateFlow(StatesGroup):
    waiting_prompt = State()
    waiting_credit_user = State()
    waiting_credit_amount = State()


# ========== KEYBOARDS ==========

def language_keyboard():
    kb = InlineKeyboardBuilder()
    kb.button(text="🇷🇺 Русский", callback_data="lang:ru")
    kb.button(text="🇬🇧 English", callback_data="lang:en")
    kb.adjust(2)
    return kb.as_markup()


def main_keyboard(lang, is_admin=False):
    t = TEXT[lang]
    kb = InlineKeyboardBuilder()

    kb.button(text=t["photo"], callback_data="section:photo")
    kb.button(text=t["video"], callback_data="section:video")
    kb.button(text=t["music"], callback_data="section:music")
    kb.button(text=t["slides"], callback_data="section:slides")
    kb.button(text=t["balance"], callback_data="balance")
    kb.button(text=t["topup"], callback_data="topup")
    kb.button(text=t["history"], callback_data="history")
    kb.button(text=t["help"], callback_data="help")

    if is_admin:
        kb.button(text=t["admin"], callback_data="admin")

    kb.adjust(2, 2, 2, 2, 1)
    return kb.as_markup()


def back_keyboard(lang, target="menu"):
    kb = InlineKeyboardBuilder()
    kb.button(text=TEXT[lang]["back"], callback_data=f"back:{target}")
    return kb.as_markup()


def options_keyboard(lang, section):
    t = TEXT[lang]
    kb = InlineKeyboardBuilder()

    if section == "photo":
        for option in ("1:1", "16:9", "9:16", "4:3"):
            kb.button(text=option, callback_data=f"option:{option}")
        kb.adjust(2, 2)

    elif section == "video":
        for option in ("16:9", "9:16", "1:1"):
            kb.button(text=option, callback_data=f"option:{option}")
        kb.adjust(3)

    elif section == "slides":
        for number in (5, 10, 15, 20):
            kb.button(text=str(number), callback_data=f"option:{number}")
        kb.adjust(2, 2)

    kb.button(text=t["back"], callback_data="back:menu")
    return kb.as_markup()


def admin_keyboard(lang):
    t = TEXT[lang]
    kb = InlineKeyboardBuilder()
    kb.button(text=t["stats"], callback_data="admin:stats")
    kb.button(text=t["admin_credit"], callback_data="admin:credit")
    kb.button(text=t["main"], callback_data="admin:home")
    kb.adjust(1)
    return kb.as_markup()


# ========== BOT ==========

bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)

dp = Dispatcher(storage=MemoryStorage())


async def get_language(user_id):
    user = await get_user(user_id)
    if user and user[0] in ("ru", "en"):
        return user[0]
    return None


async def show_menu(target, user_id, lang):
    await target.edit_text(
        TEXT[lang]["welcome"],
        reply_markup=main_keyboard(lang, user_id == ADMIN_ID)
    )


# ========== START ==========

@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await add_user(message.from_user.id)

    lang = await get_language(message.from_user.id)

    if lang:
        await message.answer(
            TEXT[lang]["welcome"],
            reply_markup=main_keyboard(
                lang, message.from_user.id == ADMIN_ID
            )
        )
    else:
        await message.answer(
            TEXT["ru"]["language"] + "\nChoose your language:",
            reply_markup=language_keyboard()
        )


@dp.message(Command("language"))
async def change_language(message: Message, state: FSMContext):
    await state.clear()
    await add_user(message.from_user.id)
    await message.answer(
        "🌍 Choose your language / Выбери язык:",
        reply_markup=language_keyboard()
    )


@dp.callback_query(F.data.startswith("lang:"))
async def choose_language(callback: CallbackQuery, state: FSMContext):
    lang = callback.data.split(":")[1]

    if lang not in ("ru", "en"):
        await callback.answer()
        return

    await add_user(callback.from_user.id)
    await set_language(callback.from_user.id, lang)
    await state.clear()

    await callback.message.edit_text(
        TEXT[lang]["language_saved"] + "\n\n" + TEXT[lang]["welcome"],
        reply_markup=main_keyboard(
            lang, callback.from_user.id == ADMIN_ID
        )
    )
    await callback.answer()


# ========== CREATE SECTIONS ==========

@dp.callback_query(F.data.startswith("section:"))
async def open_section(callback: CallbackQuery, state: FSMContext):
    lang = await get_language(callback.from_user.id)

    if not lang:
        await callback.answer("Choose your language first.", show_alert=True)
        return

    section = callback.data.split(":")[1]

    if section not in ("photo", "video", "music", "slides"):
        await callback.answer()
        return

    await state.clear()
    await state.update_data(section=section, lang=lang)

    if section in ("photo", "video", "slides"):
        key = {
            "photo": "size",
            "video": "ratio",
            "slides": "count"
        }[section]

        await state.update_data(previous_screen="options")

        await callback.message.edit_text(
            TEXT[lang][key],
            reply_markup=options_keyboard(lang, section)
        )
    else:
        await state.update_data(previous_screen="menu")
        await state.set_state(CreateFlow.waiting_prompt)

        await callback.message.edit_text(
            TEXT[lang]["prompt"],
            reply_markup=back_keyboard(lang, "menu")
        )

    await callback.answer()


@dp.callback_query(F.data.startswith("option:"))
async def choose_option(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get("lang", "ru")
    option = callback.data.split(":", 1)[1]

    if data.get("section") not in ("photo", "video", "slides"):
        await callback.answer()
        return

    await state.update_data(option=option, previous_screen="options")
    await state.set_state(CreateFlow.waiting_prompt)

    await callback.message.edit_text(
        TEXT[lang]["prompt"] + "\n\n" +
        TEXT[lang]["selected"].format(escape(option)),
        reply_markup=back_keyboard(lang, "options")
    )
    await callback.answer()


@dp.message(CreateFlow.waiting_prompt)
async def receive_prompt(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("lang", "ru")

    if not message.text or not message.text.strip():
        await message.answer(TEXT[lang]["prompt"])
        return

    prompt = message.text.strip()

    if len(prompt) > 4000:
        await message.answer(
            "❌ Максимальная длина описания — 4000 символов."
            if lang == "ru" else
            "❌ Maximum prompt length is 4000 characters."
        )
        return

    section = data.get("section", "photo")
    option = data.get("option")

    await save_request(
        message.from_user.id,
        section,
        prompt,
        option
    )

    await state.clear()

    await message.answer(
        TEXT[lang]["received"],
        reply_markup=main_keyboard(
            lang, message.from_user.id == ADMIN_ID
        )
    )


# ========== BACK BUTTON ==========

@dp.callback_query(F.data.startswith("back:"))
async def go_back(callback: CallbackQuery, state: FSMContext):
    target = callback.data.split(":")[1]
    data = await state.get_data()
    lang = await get_language(callback.from_user.id) or "ru"

    if target == "menu":
        await state.clear()
        await show_menu(
            callback.message,
            callback.from_user.id,
            lang
        )

    elif target == "options":
        section = data.get("section", "photo")

        key = {
            "photo": "size",
            "video": "ratio",
            "slides": "count"
        }.get(section, "size")

        await state.set_state(None)

        await callback.message.edit_text(
            TEXT[lang][key],
            reply_markup=options_keyboard(lang, section)
        )

    await callback.answer()


# ========== BALANCE ==========

@dp.callback_query(F.data == "balance")
async def balance(callback: CallbackQuery):
    user = await get_user(callback.from_user.id)
    lang, credits = user if user else ("ru", 0)

    await callback.message.edit_text(
        TEXT[lang]["balance_text"].format(credits),
        reply_markup=back_keyboard(lang)
    )
    await callback.answer()


# ========== TOP UP ==========

@dp.callback_query(F.data == "topup")
async def topup(callback: CallbackQuery):
    lang = await get_language(callback.from_user.id) or "ru"

    await callback.message.edit_text(
        TEXT[lang]["topup_info"],
        reply_markup=back_keyboard(lang)
    )
    await callback.answer()


# ========== HISTORY ==========

@dp.callback_query(F.data == "history")
async def history(callback: CallbackQuery):
    lang = await get_language(callback.from_user.id) or "ru"

    async with aiosqlite.connect(DB) as db:
        async with db.execute(
            "SELECT section, prompt, created_at FROM history "
            "WHERE user_id = ? ORDER BY id DESC LIMIT 10",
            (callback.from_user.id,)
        ) as cursor:
            records = await cursor.fetchall()

    if not records:
        text = TEXT[lang]["history_empty"]
    else:
        names = {
            "photo": "Фото" if lang == "ru" else "Image",
            "video": "Видео" if lang == "ru" else "Video",
            "music": "Музыка" if lang == "ru" else "Music",
            "slides": "Презентация" if lang == "ru" else "Presentation"
        }

        lines = [TEXT[lang]["history_title"]]

        for section, prompt, created_at in records:
            name = names.get(section, section)
            safe_prompt = escape(prompt[:100])
            lines.append(
                f"\n• <b>{name}</b>\n{safe_prompt}\n"
                f"<i>{created_at}</i>"
            )

        text = "\n".join(lines)

    await callback.message.edit_text(
        text,
        reply_markup=back_keyboard(lang)
    )
    await callback.answer()


# ========== HELP ==========

@dp.callback_query(F.data == "help")
async def help_menu(callback: CallbackQuery):
    lang = await get_language(callback.from_user.id) or "ru"

    await callback.message.edit_text(
        TEXT[lang]["help_text"],
        reply_markup=back_keyboard(lang)
    )
    await callback.answer()


# ========== ADMIN PANEL ==========

@dp.message(Command("admin"))
async def admin_command(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔ Access denied.")
        return

    lang = await get_language(message.from_user.id) or "ru"

    await message.answer(
        TEXT[lang]["admin_title"],
        reply_markup=admin_keyboard(lang)
    )


@dp.callback_query(F.data == "admin")
async def open_admin(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Access denied", show_alert=True)
        return

    lang = await get_language(callback.from_user.id) or "ru"

    await callback.message.edit_text(
        TEXT[lang]["admin_title"],
        reply_markup=admin_keyboard(lang)
    )
    await callback.answer()


@dp.callback_query(F.data == "admin:stats")
async def admin_stats(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Access denied", show_alert=True)
        return

    async with aiosqlite.connect(DB) as db:
        async with db.execute(
            "SELECT COUNT(*), COALESCE(SUM(credits), 0) FROM users"
        ) as cursor:
            users, credits = await cursor.fetchone()

    lang = await get_language(callback.from_user.id) or "ru"

    await callback.message.edit_text(
        TEXT[lang]["stats_text"].format(users, credits),
        reply_markup=admin_keyboard(lang)
    )
    await callback.answer()


# ========== ADMIN: ADD CREDITS ==========

@dp.callback_query(F.data == "admin:credit")
async def admin_credit_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Access denied", show_alert=True)
        return

    lang = await get_language(callback.from_user.id) or "ru"

    await state.clear()
    await state.set_state(CreateFlow.waiting_credit_user)

    kb = InlineKeyboardBuilder()
    kb.button(text=TEXT[lang]["cancel"], callback_data="admin:cancel")

    await callback.message.edit_text(
        TEXT[lang]["ask_user_id"],
        reply_markup=kb.as_markup()
    )
    await callback.answer()


@dp.message(CreateFlow.waiting_credit_user)
async def admin_get_user_id(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return

    lang = await get_language(message.from_user.id) or "ru"

    try:
        user_id = int(message.text.strip())
    except (ValueError, AttributeError):
        await message.answer(TEXT[lang]["invalid_number"])
        return

    user = await get_user(user_id)

    if not user:
        await message.answer(TEXT[lang]["user_not_found"])
        return

    await state.update_data(target_user=user_id)
    await state.set_state(CreateFlow.waiting_credit_amount)

    await message.answer(TEXT[lang]["ask_amount"])


@dp.message(CreateFlow.waiting_credit_amount)
async def admin_get_credit_amount(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return

    lang = await get_language(message.from_user.id) or "ru"

    try:
        amount = int(message.text.strip())
        if amount <= 0 or amount > 1000000:
            raise ValueError
    except (ValueError, AttributeError):
        await message.answer(TEXT[lang]["invalid_number"])
        return

    data = await state.get_data()
    user_id = data["target_user"]

    await add_credits(user_id, amount)
    await state.clear()

    await message.answer(
        TEXT[lang]["credit_added"].format(amount, user_id)
    )


@dp.callback_query(F.data == "admin:cancel")
async def admin_cancel(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Access denied", show_alert=True)
        return

    await state.clear()
    lang = await get_language(callback.from_user.id) or "ru"

    await callback.message.edit_text(
        TEXT[lang]["cancelled"],
        reply_markup=admin_keyboard(lang)
    )
    await callback.answer()


@dp.callback_query(F.data == "admin:home")
async def admin_home(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Access denied", show_alert=True)
        return

    await state.clear()
    lang = await get_language(callback.from_user.id) or "ru"

    await show_menu(
        callback.message,
        callback.from_user.id,
        lang
    )
    await callback.answer()


# ========== RUN ==========

async def main():
    await init_db()

    print("CreateX AI is running!")

    await bot.delete_webhook(drop_pending_updates=True)

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())


