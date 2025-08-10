
import asyncio
import logging
import re
from datetime import datetime, timedelta
from typing import Dict

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
)

from config import settings

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("citygadget_bot")

bot = Bot(token=settings.BOT_TOKEN, parse_mode="HTML")
dp = Dispatcher()

# === In-memory storage (MVP). For production use Redis/DB ===
RATE_LIMIT: Dict[int, datetime] = {}
DIALOG_STATE: Dict[int, str] = {}  # "idle" | "lead_name" | "lead_phone"

# === FAQ (regex -> answer) tuned for CityGadget ===
FAQ = {
    r"(?i)(где.*находим|адрес|как доехать|контакт)": (
        "Мы в ТК «Космос» и ТЦ «Кольцо», Челябинск. "
        "Маршрут и часы на сайте: <a href='https://city-gadget.ru/contacts/'>Контакты</a>"
    ),
    r"(?i)(режим|время работы|график|когда открыты)": (
        "Работаем ежедневно. Точные часы смотрите на сайте или уточните здесь — ответим быстро."
    ),
    r"(?i)(брон(ь|ировка)|бронеплён|бронеплен|пленк|плёнк)": (
        "Делаем бронирование дисплеев на плоттере SkyCut по лекалам. "
        "Подберём текстуру, гарантия качества."
    ),
    r"(?i)(trade.?in|трейд.?ин)": (
        "Принимаем смартфоны по Trade‑in, стоимость нового уменьшается. "
        "Принесите устройство — оценим за 10 минут."
    ),
    r"(?i)(рассрочк|кредит|сплит|яндекс.*сплит|yandex pay)": (
        "Есть Яндекс Сплит и оформление через наших брокеров. Паспорт, 10–15 минут на одобрение."
    ),
    r"(?i)(гаранти|возврат|обмен|30 дней)": (
        "Обмен/возврат — до 30 дней при соблюдении условий. Поможем разобраться в каждом случае."
    ),
    r"(?i)(iphone|айфон).*(16|15)": (
        "Свежие модели в наличии. Напишите объём памяти и цвет — предложу вариант и цену."
    ),
}

MAIN_KB = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📱 Каталог"), KeyboardButton(text="🛠 Ремонт")],
        [KeyboardButton(text="💬 Задать вопрос"), KeyboardButton(text="📞 Оставить заявку")],
        [KeyboardButton(text="📍 Адреса"), KeyboardButton(text="⏰ Время работы")],
    ], resize_keyboard=True
)

CATALOG_KB = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="Смартфоны", url="https://city-gadget.ru/catalog/smartfony/")],
        [InlineKeyboardButton(text="Аксессуары", url="https://city-gadget.ru/catalog/aksessuary/")],
        [InlineKeyboardButton(text="Бронирование плёнкой", url="https://city-gadget.ru/")],
    ]
)

CONTACT_KB = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="📞 Поделиться номером", request_contact=True)],
              [KeyboardButton(text="⬅️ Назад")]], resize_keyboard=True
)

ADMIN_IDS = {int(x) for x in settings.ADMIN_IDS.split(',') if x.strip()} if settings.ADMIN_IDS else set()
FORWARD_CHAT_ID = int(settings.FORWARD_CHAT_ID) if settings.FORWARD_CHAT_ID else None

def rate_limited(user_id: int, seconds: int = 2) -> bool:
    now = datetime.utcnow()
    until = RATE_LIMIT.get(user_id)
    if until and until > now:
        return True
    RATE_LIMIT[user_id] = now + timedelta(seconds=seconds)
    return False

def faq_answer(text: str) -> str | None:
    for pattern, answer in FAQ.items():
        if re.search(pattern, text):
            return answer
    return None

@dp.message(CommandStart())
async def on_start(message: Message):
    await message.answer(
        "<b>CityGadget</b> — смартфоны, аксессуары, ремонт.\n"
        "Задайте вопрос или выберите действие ниже.",
        reply_markup=MAIN_KB
    )

@dp.message(Command("help"))
async def on_help(message: Message):
    await message.answer(
        "Команды:\n"
        "/start — меню\n"
        "/help — помощь\n"
        "/status — статус заявки (пока вручную)\n"
        "/manager — сразу написать менеджеру",
    )

@dp.message(Command("manager"))
async def to_manager(message: Message):
    if FORWARD_CHAT_ID:
        await message.answer("Передал ваше сообщение менеджеру. Ответим как можно быстрее.")
        await bot.forward_message(chat_id=FORWARD_CHAT_ID, from_chat_id=message.chat.id, message_id=message.message_id)
    else:
        await message.answer("Канал для менеджера не настроен. Сообщите администратору.")

@dp.message(Command("status"))
async def status_stub(message: Message):
    await message.answer("Пока без интеграции с CRM/1С. Напишите номер телефона — проверим вручную.")

@dp.message(F.text == "📱 Каталог")
async def catalog(message: Message):
    await message.answer("Каталог на сайте:", reply_markup=ReplyKeyboardRemove())
    await message.answer("Откройте нужный раздел:", reply_markup=CATALOG_KB)
    await message.answer("Возврат в меню — /start", reply_markup=MAIN_KB)

@dp.message(F.text == "🛠 Ремонт")
async def repair(message: Message):
    await message.answer("Приём и ремонт любой сложности. Напишите модель и проблему — ответим по цене/срокам.")

@dp.message(F.text == "📍 Адреса")
async def addresses(message: Message):
    await message.answer("Челябинск, ТК «Космос» и ТЦ «Кольцо». Для маршрута и времени работы — раздел Контакты на сайте.")

@dp.message(F.text == "⏰ Время работы")
async def schedule(message: Message):
    await message.answer("Ежедневно. Точные часы — на сайте или уточняйте здесь.")

@dp.message(F.text == "💬 Задать вопрос")
async def ask(message: Message):
    await message.answer("Напишите ваш вопрос. Я попробую ответить или передам менеджеру.")

@dp.message(F.text == "📞 Оставить заявку")
async def leave_request(message: Message):
    DIALOG_STATE[message.from_user.id] = "lead_name"
    await message.answer("Как к вам обращаться?", reply_markup=ReplyKeyboardRemove())

@dp.message(F.contact)
async def got_contact(message: Message):
    # Быстрый лид из контакта
    text = (f"ЛИД (контакт):\n"
            f"Имя TG: {message.from_user.full_name}\n"
            f"Телефон: {message.contact.phone_number}")
    await notify_manager(text, message)
    await message.answer("Спасибо! Передал менеджеру. Свяжемся в ближайшее время.", reply_markup=MAIN_KB)

@dp.message()
async def on_message(message: Message):
    user_id = message.from_user.id
    text = (message.text or "").strip()

    if rate_limited(user_id):
        return

    state = DIALOG_STATE.get(user_id, "idle")

    if state == "lead_name":
        DIALOG_STATE[user_id] = "lead_phone"
        message.bot_data[f"lead_name_{user_id}"] = text[:128]
        await message.answer("Ок, номер телефона? Можно нажать кнопку ниже.", reply_markup=CONTACT_KB)
        return

    if state == "lead_phone":
        phone = normalize_phone(text)
        if not phone:
            await message.answer("Не похоже на номер. Пришлите номер или нажмите кнопку.")
            return
        name = message.bot_data.get(f"lead_name_{user_id}", message.from_user.full_name)
        DIALOG_STATE[user_id] = "idle"
        await message.answer("Спасибо! Заявка принята.", reply_markup=MAIN_KB)
        await notify_manager(f"ЛИД: {name}\nТелефон: {phone}\nTG: @{message.from_user.username or '—'}", message)
        return

    if text:
        ans = faq_answer(text)
        if ans:
            await message.answer(ans)
            return

    if FORWARD_CHAT_ID:
        await message.answer("Передал сообщение менеджеру. Он ответит здесь же.")
        await bot.forward_message(chat_id=FORWARD_CHAT_ID, from_chat_id=message.chat.id, message_id=message.message_id)
    else:
        await message.answer("Не понял запрос. Попробуйте переформулировать или напишите /manager")

async def notify_manager(text: str, source_message: Message):
    try:
        header = ("⚠️ Новый лид/сообщение\n"
                  f"От: {source_message.from_user.full_name} (@{source_message.from_user.username or '—'})\n"
                  f"User ID: {source_message.from_user.id}\n\n")
        if FORWARD_CHAT_ID:
            await bot.send_message(FORWARD_CHAT_ID, header + text)
            try:
                await bot.forward_message(FORWARD_CHAT_ID, source_message.chat.id, source_message.message_id)
            except Exception:
                pass
    except Exception as e:
        log.exception("notify_manager error: %s", e)

def normalize_phone(text: str) -> str | None:
    digits = re.sub(r"\D+", "", text)
    if len(digits) in (10, 11):
        if len(digits) == 10:
            digits = "7" + digits
        return "+" + digits
    return None

async def main():
    log.info("Starting CityGadget bot…")
    await dp.start_polling(bot, allowed_updates=["message", "edited_message", "callback_query", "chat_member"])

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        log.info("Bot stopped")
