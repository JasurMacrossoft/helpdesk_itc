"""
Helpdesk Telegram Bot
Stack: aiogram 3.x with FSM (Finite State Machine)
"""
import asyncio
import logging
import os
import re
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message, CallbackQuery, Contact, ChatMemberUpdated,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
)
import httpx

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
API_BASE  = os.getenv("BACKEND_BASE_URL", "http://localhost:8050")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
dp  = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

# ── 14 Regions of Uzbekistan ──────────────────────────────────────────────────

UZ_REGIONS = [
    "Toshkent shahri",
    "Toshkent viloyati",
    "Andijon viloyati",
    "Farg'ona viloyati",
    "Namangan viloyati",
    "Samarqand viloyati",
    "Buxoro viloyati",
    "Qashqadaryo viloyati",
    "Surxondaryo viloyati",
    "Jizzax viloyati",
    "Sirdaryo viloyati",
    "Navoiy viloyati",
    "Xorazm viloyati",
    "Qoraqalpog'iston Respublikasi",
]

# ── i18n strings ─────────────────────────────────────────────────────────────

STRINGS = {
    "en": {
        "welcome":           "👋 Welcome to the IT HelpDesk bot!\nPlease choose your language:",
        "share_contact":     "📱 Please share your contact so we can reach you:",
        "contact_received":  "✅ Contact saved.",
        "ask_full_name":     "👤 Please enter your full name:",
        "ask_pinfl":         "🪪 Enter your PINFL (14-digit national ID number):",
        "invalid_pinfl":     "⚠️ PINFL must be exactly 14 digits. Please try again:",
        "ask_region":        "📍 Select your region:",
        "ask_district":      "🏘️ Enter your district:",
        "ask_organisation":  "🏢 Enter your organisation name:",
        "profile_complete":  "✅ Profile saved! Welcome to IT HelpDesk.",
        "welcome_back":      "👋 Welcome back, {name}!",
        "menu_title":        "📋 Main Menu",
        "btn_new_ticket":    "🎫 New Ticket",
        "btn_my_tickets":    "📂 My Tickets",
        "btn_settings":      "⚙️ Settings",
        "btn_help":          "❓ Help",
        "ask_is":            "Select the system which has the issue:",
        "ask_desc":          "Describe the problem in detail:",
        "ticket_created":    "✅ Ticket #{num} created!\n\nWe will contact you soon.",
        "no_tickets":        "You have no tickets yet.",
        "ticket_info":       "🎫 Ticket #{num}\n📦 IS: {is_name}\n📊 Status: {status}\n🕐 Created: {date}\n\n{desc}",
        "resolved_ask":      "✅ Your ticket #{num} has been marked as resolved.\n\nWas your issue actually resolved?",
        "btn_yes":           "✅ Yes, resolved",
        "btn_no":            "❌ No, still have issue",
        "thanks_yes":        "🎉 Great! Glad we could help.",
        "thanks_no":         "😔 We're sorry. Your ticket has been reopened.",
        "cancel":            "❌ Cancelled. Returning to menu.",
        "settings_title":    "⚙️ Settings\nCurrent language: {lang}\n\nChoose new language:",
        "help_text":         "ℹ️ This bot lets you submit IT support tickets.\n\n• /start — main menu\n• /cancel — cancel current action\n• /mytickets — view your tickets",
    },
    "ru": {
        "welcome":           "👋 Добро пожаловать в бот IT HelpDesk!\nПожалуйста, выберите язык:",
        "share_contact":     "📱 Пожалуйста, поделитесь контактом:",
        "contact_received":  "✅ Контакт сохранён.",
        "ask_full_name":     "👤 Введите ваше полное имя (ФИО):",
        "ask_pinfl":         "🪪 Введите ваш ПИНФЛ (14-значный национальный ID):",
        "invalid_pinfl":     "⚠️ ПИНФЛ должен содержать ровно 14 цифр. Попробуйте снова:",
        "ask_region":        "📍 Выберите ваш регион:",
        "ask_district":      "🏘️ Введите ваш район:",
        "ask_organisation":  "🏢 Введите название вашей организации:",
        "profile_complete":  "✅ Профиль сохранён! Добро пожаловать в IT HelpDesk.",
        "welcome_back":      "👋 С возвращением, {name}!",
        "menu_title":        "📋 Главное меню",
        "btn_new_ticket":    "🎫 Новый тикет",
        "btn_my_tickets":    "📂 Мои тикеты",
        "btn_settings":      "⚙️ Настройки",
        "btn_help":          "❓ Помощь",
        "ask_is":            "Выберите систему, в которой проблема:",
        "ask_desc":          "Опишите проблему подробно:",
        "ticket_created":    "✅ Тикет #{num} создан!\n\nМы свяжемся с вами в ближайшее время.",
        "no_tickets":        "У вас пока нет тикетов.",
        "ticket_info":       "🎫 Тикет #{num}\n📦 ИС: {is_name}\n📊 Статус: {status}\n🕐 Создан: {date}\n\n{desc}",
        "resolved_ask":      "✅ Ваш тикет #{num} отмечен как решённый.\n\nПроблема действительно решена?",
        "btn_yes":           "✅ Да, решена",
        "btn_no":            "❌ Нет, проблема осталась",
        "thanks_yes":        "🎉 Отлично! Рады помочь.",
        "thanks_no":         "😔 Сожалеем. Тикет открыт повторно.",
        "cancel":            "❌ Отменено. Возврат в меню.",
        "settings_title":    "⚙️ Настройки\nТекущий язык: {lang}\n\nВыберите язык:",
        "help_text":         "ℹ️ Этот бот позволяет создавать заявки в IT-поддержку.\n\n• /start — главное меню\n• /cancel — отменить действие\n• /mytickets — мои тикеты",
    },
    "uz": {
        "welcome":           "👋 IT HelpDesk botiga xush kelibsiz!\nIltimos, tilni tanlang:",
        "share_contact":     "📱 Iltimos, kontaktingizni ulashing:",
        "contact_received":  "✅ Kontakt saqlandi.",
        "ask_full_name":     "👤 To'liq ismingizni kiriting (F.I.Sh.):",
        "ask_pinfl":         "🪪 PINFL raqamingizni kiriting (14 raqamli shaxsiy ID):",
        "invalid_pinfl":     "⚠️ PINFL aynan 14 ta raqamdan iborat bo'lishi kerak. Qayta kiriting:",
        "ask_region":        "📍 Viloyatingizni tanlang:",
        "ask_district":      "🏘️ Tumaningizni kiriting:",
        "ask_organisation":  "🏢 Tashkilot nomini kiriting:",
        "profile_complete":  "✅ Profil saqlandi! IT HelpDesk botiga xush kelibsiz.",
        "welcome_back":      "👋 Xush kelibsiz, {name}!",
        "menu_title":        "📋 Asosiy menyu",
        "btn_new_ticket":    "🎫 Yangi murojaat",
        "btn_my_tickets":    "📂 Mening murojaatlarim",
        "btn_settings":      "⚙️ Sozlamalar",
        "btn_help":          "❓ Yordam",
        "ask_is":            "Muammo qaysi tizimda? Tanlang:",
        "ask_desc":          "Muammoni batafsil tavsiflang:",
        "ticket_created":    "✅ Murojaat #{num} yaratildi!\n\nTez orada siz bilan bog'lanamiz.",
        "no_tickets":        "Hozircha murojaatlaringiz yo'q.",
        "ticket_info":       "🎫 Murojaat #{num}\n📦 AT: {is_name}\n📊 Holat: {status}\n🕐 Yaratilgan: {date}\n\n{desc}",
        "resolved_ask":      "✅ #{num}-murojaat hal qilingan deb belgilandi.\n\nMuammo haqiqatan hal qilindimi?",
        "btn_yes":           "✅ Ha, hal qilindi",
        "btn_no":            "❌ Yo'q, muammo bor",
        "thanks_yes":        "🎉 Ajoyib! Yordam bera olganimizdan xursandmiz.",
        "thanks_no":         "😔 Uzur. Murojaat qayta ochildi.",
        "cancel":            "❌ Bekor qilindi. Menyuga qaytildi.",
        "settings_title":    "⚙️ Sozlamalar\nJoriy til: {lang}\n\nYangi tilni tanlang:",
        "help_text":         "ℹ️ Bu bot orqali IT qo'llab-quvvatlash murojaati yuborishingiz mumkin.\n\n• /start — asosiy menyu\n• /cancel — amalni bekor qilish\n• /mytickets — murojaatlarim",
    },
}

# Per-user language store (in production use Redis or DB)
user_lang: dict[int, str] = {}


def t(chat_id: int, key: str, **kwargs) -> str:
    lang = user_lang.get(chat_id, "en")
    s = STRINGS.get(lang, STRINGS["en"]).get(key, key)
    return s.format(**kwargs) if kwargs else s


# ── FSM States ────────────────────────────────────────────────────────────────

class StartForm(StatesGroup):
    language     = State()
    contact      = State()
    full_name    = State()
    pinfl        = State()
    region       = State()
    district     = State()
    organisation = State()

class TicketForm(StatesGroup):
    system      = State()
    description = State()


# ── Keyboards ─────────────────────────────────────────────────────────────────

def lang_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en"),
        InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
        InlineKeyboardButton(text="🇺🇿 O'zbek",  callback_data="lang:uz"),
    ]])


def contact_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Share My Contact", request_contact=True)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Cancel")]],
        resize_keyboard=True,
    )


def menu_kb(chat_id: int) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t(chat_id, "btn_new_ticket")), KeyboardButton(text=t(chat_id, "btn_my_tickets"))],
            [KeyboardButton(text=t(chat_id, "btn_settings")),   KeyboardButton(text=t(chat_id, "btn_help"))],
        ],
        resize_keyboard=True,
    )


def region_kb() -> InlineKeyboardMarkup:
    """Inline keyboard with all 14 Uzbekistan regions (2 per row)."""
    rows = []
    for i in range(0, len(UZ_REGIONS), 2):
        row = [InlineKeyboardButton(text=UZ_REGIONS[i], callback_data=f"region:{UZ_REGIONS[i]}")]
        if i + 1 < len(UZ_REGIONS):
            row.append(InlineKeyboardButton(text=UZ_REGIONS[i + 1], callback_data=f"region:{UZ_REGIONS[i + 1]}"))
        rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def resolution_kb(ticket_id: str, chat_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t(chat_id, "btn_yes"), callback_data=f"resolved:yes:{ticket_id}"),
        InlineKeyboardButton(text=t(chat_id, "btn_no"),  callback_data=f"resolved:no:{ticket_id}"),
    ]])


# ── Helpers ───────────────────────────────────────────────────────────────────

async def fetch_user_profile(telegram_id: int) -> dict | None:
    """Fetch user profile from backend. Returns None if not found."""
    try:
        async with httpx.AsyncClient(base_url=API_BASE, timeout=10) as client:
            resp = await client.get(f"/api/users/telegram/{telegram_id}")
            if resp.status_code == 200:
                return resp.json()
    except Exception as e:
        logger.error(f"Failed to fetch user profile: {e}")
    return None


# ── Group Chat Handler ────────────────────────────────────────────────────────

# In-memory debounce: avoid upserting chat metadata on every single message.
# Membership events (my_chat_member) always force an upsert.
_chat_upsert_cache: dict[int, float] = {}
_CHAT_UPSERT_INTERVAL = 300.0  # seconds


async def _post_chat_upsert(
    chat_id: int,
    title: str | None,
    chat_type: str | None,
    is_active: bool,
    force: bool = False,
):
    """Tell the backend about a group we're a member of. Debounced per chat."""
    if not force:
        now = asyncio.get_event_loop().time()
        last = _chat_upsert_cache.get(chat_id, 0.0)
        if now - last < _CHAT_UPSERT_INTERVAL:
            return
        _chat_upsert_cache[chat_id] = now
    try:
        async with httpx.AsyncClient(base_url=API_BASE, timeout=10) as client:
            await client.post(
                "/api/group-messages/chat-upsert",
                json={
                    "chat_id": chat_id,
                    "title": title,
                    "type": chat_type,
                    "is_active": is_active,
                },
            )
    except Exception as e:
        logger.error(f"Failed to upsert chat metadata: {e}")


@router.my_chat_member()
async def handle_my_chat_member(event: ChatMemberUpdated):
    """Track when the bot is added to / removed from a group or supergroup."""
    if event.chat.type not in ("group", "supergroup", "channel"):
        return
    status = event.new_chat_member.status
    # member = still in the chat; kicked/left = out.
    is_active = status in ("member", "administrator", "creator", "restricted")
    await _post_chat_upsert(
        chat_id=event.chat.id,
        title=event.chat.title,
        chat_type=event.chat.type,
        is_active=is_active,
        force=True,
    )


@router.message(F.chat.type.in_({"group", "supergroup"}))
async def handle_group_mentions(msg: Message):
    if not msg.text:
        # Even non-text events confirm we're still in the group. Refresh metadata.
        await _post_chat_upsert(msg.chat.id, msg.chat.title, msg.chat.type, True)
        return
    me = await bot.get_me()
    bot_username = me.username.lower()
    if f"@{bot_username}" not in msg.text.lower():
        # Not a mention, but still useful to know this chat is live.
        await _post_chat_upsert(msg.chat.id, msg.chat.title, msg.chat.type, True)
        return
    payload = {
        "group_id":   msg.chat.id,
        "user_id":    msg.from_user.id,
        "username":   msg.from_user.username,
        "text":       msg.text,
        "date":       msg.date.isoformat() if hasattr(msg.date, "isoformat") else None,
        "chat_title": msg.chat.title,
        "chat_type":  msg.chat.type,
    }
    try:
        async with httpx.AsyncClient(base_url=API_BASE, timeout=10) as client:
            await client.post("/api/group-messages/", json=payload)
    except Exception as e:
        logger.error(f"Failed to send group message to backend: {e}")


# ── /start ────────────────────────────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(msg: Message, state: FSMContext):
    await state.clear()

    # Check if user already has a complete profile
    profile = await fetch_user_profile(msg.from_user.id)
    if profile and profile.get("profile_complete"):
        lang = profile.get("preferred_language", "en")
        user_lang[msg.chat.id] = lang
        name = profile.get("full_name") or profile.get("first_name") or msg.from_user.first_name or ""
        await msg.answer(t(msg.chat.id, "welcome_back", name=name), reply_markup=menu_kb(msg.chat.id))
        return

    # Restore language preference if known
    if profile and profile.get("preferred_language"):
        user_lang[msg.chat.id] = profile["preferred_language"]

    await msg.answer(t(msg.chat.id, "welcome"), reply_markup=lang_kb())
    await state.set_state(StartForm.language)


# ── Language selection ────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("lang:"))
async def cb_lang(cb: CallbackQuery, state: FSMContext):
    lang = cb.data.split(":")[1]
    user_lang[cb.from_user.id] = lang
    await cb.message.edit_text(f"✅ Language set to {lang.upper()}.")
    await state.set_state(StartForm.contact)
    await cb.message.answer(t(cb.from_user.id, "share_contact"), reply_markup=contact_kb())
    await cb.answer()


# ── Contact step ─────────────────────────────────────────────────────────────

@router.message(F.contact, StartForm.contact)
async def receive_contact(msg: Message, state: FSMContext):
    phone      = msg.contact.phone_number or ""
    first_name = msg.contact.first_name or ""
    last_name  = msg.contact.last_name or ""

    if not phone:
        await msg.answer("❌ No phone number received. Please try again.", reply_markup=contact_kb())
        return

    # Save partial user record (phone + name from Telegram)
    try:
        async with httpx.AsyncClient(base_url=API_BASE, timeout=10) as client:
            user_data = {
                "telegram_id":        msg.from_user.id,
                "phone_number":       phone,
                "preferred_language": user_lang.get(msg.chat.id, "en"),
                "first_name":         first_name,
                "last_name":          last_name,
            }
            resp = await client.post("/api/users/telegram", json=user_data)
            if resp.status_code not in [200, 201]:
                logger.error(f"API error saving contact: {resp.status_code} - {resp.text}")
                await msg.answer("❌ Failed to save contact. Please try again.", reply_markup=contact_kb())
                return
    except Exception as e:
        logger.error(f"Failed to save telegram user: {e}")
        await msg.answer("❌ Connection error. Please try again.", reply_markup=contact_kb())
        return

    await state.update_data(phone=phone)
    await msg.answer(t(msg.chat.id, "contact_received"), reply_markup=ReplyKeyboardRemove())
    await state.set_state(StartForm.full_name)
    await msg.answer(t(msg.chat.id, "ask_full_name"), reply_markup=cancel_kb())


# ── Full name step ────────────────────────────────────────────────────────────

@router.message(StartForm.full_name)
async def form_full_name(msg: Message, state: FSMContext):
    full_name = msg.text.strip()
    if len(full_name) < 3:
        await msg.answer("⚠️ Name seems too short. Please enter your full name:")
        return
    await state.update_data(full_name=full_name)
    await state.set_state(StartForm.pinfl)
    await msg.answer(t(msg.chat.id, "ask_pinfl"))


# ── PINFL step ────────────────────────────────────────────────────────────────

@router.message(StartForm.pinfl)
async def form_pinfl(msg: Message, state: FSMContext):
    pinfl = msg.text.strip().replace(" ", "")
    if not pinfl.isdigit() or len(pinfl) != 14:
        await msg.answer(t(msg.chat.id, "invalid_pinfl"))
        return
    await state.update_data(pinfl=pinfl)
    await state.set_state(StartForm.region)
    await msg.answer(t(msg.chat.id, "ask_region"), reply_markup=region_kb())


# ── Region step (inline callback) ─────────────────────────────────────────────

@router.callback_query(F.data.startswith("region:"), StartForm.region)
async def cb_region(cb: CallbackQuery, state: FSMContext):
    region = cb.data.split(":", 1)[1]
    await state.update_data(region=region)
    await cb.message.edit_text(f"📍 {region}")
    await state.set_state(StartForm.district)
    await cb.message.answer(t(cb.from_user.id, "ask_district"), reply_markup=cancel_kb())
    await cb.answer()


# ── District step ────────────────────────────────────────────────────────────

@router.message(StartForm.district)
async def form_district(msg: Message, state: FSMContext):
    district = msg.text.strip()
    if len(district) < 2:
        await msg.answer("⚠️ District name too short. Please try again:")
        return
    await state.update_data(district=district)
    await state.set_state(StartForm.organisation)
    await msg.answer(t(msg.chat.id, "ask_organisation"))


# ── Organisation step (final profile step) ───────────────────────────────────

@router.message(StartForm.organisation)
async def form_organisation(msg: Message, state: FSMContext):
    organisation = msg.text.strip()
    if len(organisation) < 2:
        await msg.answer("⚠️ Organisation name too short. Please try again:")
        return

    data = await state.get_data()

    # Save complete profile to backend
    try:
        async with httpx.AsyncClient(base_url=API_BASE, timeout=10) as client:
            user_data = {
                "telegram_id":        msg.from_user.id,
                "preferred_language": user_lang.get(msg.chat.id, "en"),
                "full_name":          data.get("full_name"),
                "pinfl":              data.get("pinfl"),
                "region":             data.get("region"),
                "district":           data.get("district"),
                "organisation_name":  organisation,
            }
            resp = await client.post("/api/users/telegram", json=user_data)
            if resp.status_code not in [200, 201]:
                logger.error(f"API error saving profile: {resp.status_code} - {resp.text}")
                await msg.answer("❌ Failed to save profile. Please try /start again.")
                await state.clear()
                return
    except Exception as e:
        logger.error(f"Failed to save profile: {e}")
        await msg.answer("❌ Connection error. Please try /start again.")
        await state.clear()
        return

    await state.clear()
    await msg.answer(t(msg.chat.id, "profile_complete"), reply_markup=menu_kb(msg.chat.id))


# ── /cancel ───────────────────────────────────────────────────────────────────

@router.message(Command("cancel"))
@router.message(F.text == "❌ Cancel")
async def cmd_cancel(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer(t(msg.chat.id, "cancel"), reply_markup=menu_kb(msg.chat.id))


# ── /mytickets ────────────────────────────────────────────────────────────────

@router.message(Command("mytickets"))
async def cmd_my_tickets(msg: Message):
    await show_my_tickets(msg)


# ── Menu routing ──────────────────────────────────────────────────────────────

@router.message(F.text.in_({s["btn_new_ticket"] for s in STRINGS.values()}))
async def menu_new_ticket(msg: Message, state: FSMContext):
    # Verify profile is complete before allowing ticket creation
    profile = await fetch_user_profile(msg.from_user.id)
    if not profile or not profile.get("profile_complete"):
        await msg.answer("⚠️ Please complete your profile first. Use /start to begin.")
        return
    await state.set_state(TicketForm.system)
    await _ask_system(msg)


@router.message(F.text.in_({s["btn_my_tickets"] for s in STRINGS.values()}))
async def menu_my_tickets(msg: Message):
    await show_my_tickets(msg)


@router.message(F.text.in_({s["btn_settings"] for s in STRINGS.values()}))
async def menu_settings(msg: Message):
    lang_name = {"en": "English", "ru": "Русский", "uz": "O'zbek"}.get(user_lang.get(msg.chat.id, "en"), "English")
    await msg.answer(t(msg.chat.id, "settings_title", lang=lang_name), reply_markup=lang_kb())


@router.message(F.text.in_({s["btn_help"] for s in STRINGS.values()}))
async def menu_help(msg: Message):
    await msg.answer(t(msg.chat.id, "help_text"), reply_markup=menu_kb(msg.chat.id))


# ── Ticket wizard FSM ─────────────────────────────────────────────────────────

async def _ask_system(msg: Message):
    """Fetch systems from backend and display selection keyboard."""
    try:
        async with httpx.AsyncClient(base_url=API_BASE, timeout=10) as client:
            resp = await client.get("/api/systems/")
            resp.raise_for_status()
            systems = resp.json()
    except Exception as e:
        logger.error(f"Failed to load systems: {e}")
        systems = []

    if systems:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=s["name"], callback_data=f"system:{s['id']}:{s['name']}")]
            for s in systems
        ])
        await msg.answer(t(msg.chat.id, "ask_is"), reply_markup=keyboard)
    else:
        await msg.answer(t(msg.chat.id, "ask_is"))


@router.callback_query(F.data.startswith("system:"))
async def cb_system(cb: CallbackQuery, state: FSMContext):
    parts = cb.data.split(":", 2)
    system_id   = parts[1]
    system_name = parts[2] if len(parts) > 2 else system_id
    await state.update_data(system_id=system_id, is_name=system_name)
    await state.set_state(TicketForm.description)
    await cb.message.edit_text(f"✅ {system_name}\n\n{t(cb.from_user.id, 'ask_desc')}")
    await cb.answer()


@router.message(TicketForm.system)
async def form_system_text(msg: Message, state: FSMContext):
    """Fallback: user typed system name instead of clicking button."""
    is_name = msg.text.strip()
    await state.update_data(is_name=is_name, system_id=None)
    await state.set_state(TicketForm.description)
    await msg.answer(t(msg.chat.id, "ask_desc"))


@router.message(TicketForm.description)
async def form_description(msg: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()

    # Fetch full profile
    profile = await fetch_user_profile(msg.from_user.id)
    if not profile:
        await msg.answer("⚠️ Profile not found. Please use /start to set up your profile.", reply_markup=menu_kb(msg.chat.id))
        return

    payload = {
        "organisation_name": profile.get("organisation_name"),
        "employee_name":     profile.get("full_name") or profile.get("first_name") or "Unknown",
        "contact":           profile.get("full_name") or profile.get("first_name") or "Unknown",
        "phone":             profile.get("phone_number"),
        "system_id":         data.get("system_id"),
        "is_name":           data.get("is_name"),
        "region":            profile.get("region"),
        "description":       msg.text.strip(),
        "language":          user_lang.get(msg.chat.id, "en"),
        "telegram_chat_id":  msg.chat.id,
    }

    try:
        async with httpx.AsyncClient(base_url=API_BASE, timeout=10) as client:
            resp = await client.post("/api/tickets/", json=payload)
            resp.raise_for_status()
            ticket = resp.json()
        await msg.answer(
            t(msg.chat.id, "ticket_created", num=ticket["ticket_number"]),
            reply_markup=menu_kb(msg.chat.id),
        )
    except Exception as e:
        logger.error(f"Ticket creation failed: {e}")
        logger.error(f"Payload was: {payload}")
        await msg.answer("⚠️ Failed to create ticket. Please try again later.", reply_markup=menu_kb(msg.chat.id))


# ── My Tickets ────────────────────────────────────────────────────────────────

async def show_my_tickets(msg: Message):
    try:
        async with httpx.AsyncClient(base_url=API_BASE, timeout=10) as client:
            resp = await client.get(f"/api/tickets/by-chat/{msg.chat.id}")
            if resp.status_code == 200:
                items = resp.json().get("items", [])
            else:
                items = []
    except Exception as e:
        logger.error(f"My tickets failed: {e}")
        items = []

    if not items:
        await msg.answer(t(msg.chat.id, "no_tickets"), reply_markup=menu_kb(msg.chat.id))
        return

    for ticket in items[:5]:
        created = ticket["created_at"][:10]
        await msg.answer(
            t(msg.chat.id, "ticket_info",
              num=ticket["ticket_number"],
              is_name=ticket["is_name"],
              status=ticket["status"].upper(),
              date=created,
              desc=ticket["description"][:200]),
        )


# ── Resolution feedback callbacks ─────────────────────────────────────────────

@router.callback_query(F.data.startswith("resolved:"))
async def cb_resolved(cb: CallbackQuery):
    _, answer, ticket_id = cb.data.split(":", 2)
    resolved = answer == "yes"

    try:
        async with httpx.AsyncClient(base_url=API_BASE, timeout=10) as client:
            await client.post(f"/api/tickets/{ticket_id}/resolution-feedback",
                              json={"resolved": resolved})
            if resolved:
                await client.post(f"/api/solutions/from-ticket/{ticket_id}")
    except Exception as e:
        logger.error(f"Resolution feedback failed: {e}")

    reply_key = "thanks_yes" if resolved else "thanks_no"
    await cb.message.edit_text(t(cb.from_user.id, reply_key))
    await cb.answer()


# ── Notification helper (called by admin backend) ─────────────────────────────

async def notify_user(chat_id: int, ticket_id: str, ticket_number: int, lang: str = "en"):
    """Send resolution confirmation request to user."""
    user_lang[chat_id] = lang
    kb = resolution_kb(ticket_id, chat_id)
    await bot.send_message(
        chat_id,
        t(chat_id, "resolved_ask", num=ticket_number),
        reply_markup=kb,
    )


# ── Entry point ───────────────────────────────────────────────────────────────

async def main():
    logger.info("Starting HelpDesk bot...")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
