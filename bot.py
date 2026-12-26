import os
import re
import logging
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# Loglarni sozlash
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Railway Environment Variables dan o'qiladi
BOT_TOKEN = os.environ.get("BOT_TOKEN", "BU_YERGA_BOT_TOKENINGIZNI_QOYING")
CHANNEL_USERNAME = os.environ.get("CHANNEL_USERNAME", "@visionary_efootball")
CHANNEL_URL = os.environ.get("CHANNEL_URL", "https://t.me/visionary_efootball")

# Holatlar (States)
STATE_NONE = "none"
STATE_PHOTO = "photo"
STATE_PRICE = "price"
STATE_GOOGLE = "google"
STATE_USERNAME = "username"
STATE_EXTRA_CHOICE = "extra_choice"
STATE_EXTRA_TEXT = "extra_text"
STATE_PREVIEW = "preview"
STATE_EDIT_MENU = "edit_menu"

# Behayo va so'kinish so'zlar ro'yxati (o'zingiz istagancha kengaytirishingiz mumkin)
BAD_WORDS = [
    "sik", "qotoq", "qo'toq", "am", "jalab", "fohisha", "harom", "xarom",
    "dalbayob", "dolboeb", "gandon", "blya", "suka", "pidar", "pidr",
    "nahuy", "naxuy", "poxuy", "pohuy", "oneni", "onangni", "otangni",
    "chort", "sharmanda", "kot", "ko't", "qanjig", "qanjiq", "it",
]

# Havolalarni aniqlash uchun regex
LINK_PATTERN = re.compile(
    r"(https?://\S+|www\.\S+|t\.me/\S+|telegram\.me/\S+|@\w+|\b\w+\.(uz|com|ru|net|org|me|info|io|co|xyz)\b)",
    re.IGNORECASE,
)


def bold(text: str) -> str:
    """Barcha matnlarni Telegram uchun to'q qora (bold) formatga o'tkazadi."""
    escaped = (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    return f"<b>{escaped}</b>"


def contains_link(text: str) -> bool:
    """Matnda havola bor-yo'qligini tekshiradi."""
    return bool(LINK_PATTERN.search(text))


def contains_bad_words(text: str) -> bool:
    """Matnda behayo yoki so'kinish so'zlar bor-yo'qligini tekshiradi."""
    lowered = text.lower()
    for word in BAD_WORDS:
        if word in lowered:
            return True
    return False


async def is_subscribed(bot, user_id: int) -> bool:
    """Foydalanuvchi kanalga obuna bo'lganligini tekshiradi."""
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        return member.status in ("member", "administrator", "creator")
    except Exception as e:
        logger.error(f"Obunani tekshirishda xatolik: {e}")
        return False


def get_sub_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Obuna bo'lish", url=CHANNEL_URL)],
        [InlineKeyboardButton("Obunani tekshirish", callback_data="check_sub")],
    ])


def get_start_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("E'lon berish", callback_data="start_post")],
        [InlineKeyboardButton("Bekor qilish", callback_data="cancel_post")],
    ])


def get_back_keyboard(target: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Orqaga", callback_data=f"back:{target}")],
    ])


def get_google_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Ulangan", callback_data="google:Ulangan"),
            InlineKeyboardButton("Toza", callback_data="google:Toza"),
        ],
        [InlineKeyboardButton("Orqaga", callback_data="back:price")],
    ])


def get_extra_choice_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Ha", callback_data="extra:yes"),
            InlineKeyboardButton("Shart emas", callback_data="extra:no"),
        ],
        [InlineKeyboardButton("Orqaga", callback_data="back:username")],
    ])


def get_preview_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Yuborish", callback_data="publish"),
            InlineKeyboardButton("Tahrirlash", callback_data="edit_menu"),
        ],
        [InlineKeyboardButton("Orqaga", callback_data="back:extra_choice")],
    ])


def get_edit_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Rasm", callback_data="edit:photo")],
        [InlineKeyboardButton("Narxi", callback_data="edit:price")],
        [InlineKeyboardButton("Google va Game center", callback_data="edit:google")],
        [InlineKeyboardButton("Murojaat", callback_data="edit:username")],
        [InlineKeyboardButton("Qo'shimcha ma'lumot", callback_data="edit:extra")],
        [InlineKeyboardButton("Orqaga", callback_data="back:preview")],
    ])


def format_ad_caption(data: dict) -> str:
    """E'lon qolipini shakllantiradi."""
    price = data.get("price", "")
    google = data.get("google", "")
    username = data.get("username", "")
    extra = data.get("extra", "Yo'q")
    return (
        f"Rasm:\n"
        f"Narxi: {price}\n"
        f"Google va Game center: {google}\n"
        f"Murojaat: {username}\n"
        f"Qo'shimcha ma'lumot: {extra}\n\n"
        f"@visionary_efootball"
    )


async def send_preview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tayyor e'lonni foydalanuvchiga ko'rsatadi."""
    data = context.user_data
    caption_text = format_ad_caption(data)
    photo_id = data.get("photo")
    context.user_data["state"] = STATE_PREVIEW
    context.user_data["editing_field"] = None

    chat_id = update.effective_chat.id
    full_text = f"{caption_text}\n\nE'lon kanalga yuborish uchun tayyor!"
    await context.bot.send_photo(
        chat_id=chat_id,
        photo=photo_id,
        caption=bold(full_text),
        parse_mode="HTML",
        reply_markup=get_preview_keyboard(),
    )


async def show_step(chat_id: int, context: ContextTypes.DEFAULT_TYPE, state: str):
    """Kerakli bosqichni chiqaradi."""
    context.user_data["state"] = state

    if state == STATE_PHOTO:
        await context.bot.send_message(
            chat_id=chat_id,
            text=bold("E'lon yaratishni boshlamoqdasiz. Birinchi navbatda akkaunt rasmni yuboring"),
            parse_mode="HTML",
            reply_markup=get_back_keyboard("start_menu"),
        )
    elif state == STATE_PRICE:
        await context.bot.send_message(
            chat_id=chat_id,
            text=bold("Akkauntga qo'ymoqchi bo'lgan narxni yozing."),
            parse_mode="HTML",
            reply_markup=get_back_keyboard("photo"),
        )
    elif state == STATE_GOOGLE:
        await context.bot.send_message(
            chat_id=chat_id,
            text=bold("Akkauntingiz Google play va Game centerga ulanganmi?"),
            parse_mode="HTML",
            reply_markup=get_google_keyboard(),
        )
    elif state == STATE_USERNAME:
        await context.bot.send_message(
            chat_id=chat_id,
            text=bold("Siz bilan bog'lanishlari uchun username qoldiring"),
            parse_mode="HTML",
            reply_markup=get_back_keyboard("google"),
        )
    elif state == STATE_EXTRA_CHOICE:
        await context.bot.send_message(
            chat_id=chat_id,
            text=bold("Qo'shimcha ma'lumot kiritishni xohlaysizmi?"),
            parse_mode="HTML",
            reply_markup=get_extra_choice_keyboard(),
        )
    elif state == STATE_EXTRA_TEXT:
        await context.bot.send_message(
            chat_id=chat_id,
            text=bold("Qo'shimcha ma'lumotni yozing:"),
            parse_mode="HTML",
            reply_markup=get_back_keyboard("extra_choice"),
        )


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/start buyrug'i."""
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    subscribed = await is_subscribed(context.bot, user_id)
    if not subscribed:
        context.user_data["state"] = STATE_NONE
        await context.bot.send_message(
            chat_id=chat_id,
            text=bold("Botdan foydalanish uchun quyidagi kanalga obuna bo'lishingiz kerak"),
            parse_mode="HTML",
            reply_markup=get_sub_keyboard(),
        )
        return

    context.user_data["state"] = STATE_NONE
    await context.bot.send_message(
        chat_id=chat_id,
        text=bold("Ajoyib! E'lon berishni hoziroq boshlashingiz mumkin"),
        parse_mode="HTML",
        reply_markup=get_start_menu_keyboard(),
    )


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Barcha inline tugmalarni boshqaradi."""
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id
    chat_id = query.message.chat_id

    # Obunani tekshirish
    if data == "check_sub":
        if await is_subscribed(context.bot, user_id):
            context.user_data["state"] = STATE_NONE
            await context.bot.send_message(
                chat_id=chat_id,
                text=bold("Ajoyib! E'lon berishni hoziroq boshlashingiz mumkin"),
                parse_mode="HTML",
                reply_markup=get_start_menu_keyboard(),
            )
        else:
            await context.bot.send_message(
                chat_id=chat_id,
                text=bold("Botdan foydalanish uchun quyidagi kanalga obuna bo'lishingiz kerak"),
                parse_mode="HTML",
                reply_markup=get_sub_keyboard(),
            )
        return

    # E'lon berishni boshlash
    if data == "start_post":
        if not await is_subscribed(context.bot, user_id):
            await context.bot.send_message(
                chat_id=chat_id,
                text=bold("Botdan foydalanish uchun quyidagi kanalga obuna bo'lishingiz kerak"),
                parse_mode="HTML",
                reply_markup=get_sub_keyboard(),
            )
            return
        context.user_data.clear()
        await show_step(chat_id, context, STATE_PHOTO)
        return

    # Bekor qilish
    if data == "cancel_post":
        context.user_data.clear()
        await context.bot.send_message(
            chat_id=chat_id,
            text=bold("E'lon berishni boshlash bekor qilindi, istalgan payt /start buyrug'ini bosishingiz mumkin."),
            parse_mode="HTML",
        )
        return

    # Orqaga tugmalari
    if data.startswith("back:"):
        target = data.split(":", 1)[1]
        editing = context.user_data.get("editing_field")

        # Tahrirlashdan chiqib, tayyor e'longa qaytish
        if target == "preview":
            await send_preview(update, context)
            return

        # Agar tahrirlash rejimida Orqaga bosilsa, o'zgarish saqlanmaydi va previewga qaytadi
        if editing:
            context.user_data["editing_field"] = None
            await send_preview(update, context)
            return

        # Oddiy ketma-ketlikda orqaga qaytish (joriy maydon saqlanmaydi)
        current_state = context.user_data.get("state")
        if current_state == STATE_PHOTO:
            context.user_data.pop("photo", None)
        elif current_state == STATE_PRICE:
            context.user_data.pop("price", None)
        elif current_state == STATE_GOOGLE:
            context.user_data.pop("google", None)
        elif current_state == STATE_USERNAME:
            context.user_data.pop("username", None)
        elif current_state in (STATE_EXTRA_CHOICE, STATE_EXTRA_TEXT):
            context.user_data.pop("extra", None)

        if target == "start_menu":
            context.user_data["state"] = STATE_NONE
            await context.bot.send_message(
                chat_id=chat_id,
                text=bold("Ajoyib! E'lon berishni hoziroq boshlashingiz mumkin"),
                parse_mode="HTML",
                reply_markup=get_start_menu_keyboard(),
            )
        else:
            await show_step(chat_id, context, target)
        return

    # Google va Game center tanlovi
    if data.startswith("google:"):
        choice = data.split(":", 1)[1]
        context.user_data["google"] = choice
        if context.user_data.get("editing_field") == "google":
            await send_preview(update, context)
        else:
            await show_step(chat_id, context, STATE_USERNAME)
        return

    # Qo'shimcha ma'lumot tanlovi
    if data == "extra:yes":
        await show_step(chat_id, context, STATE_EXTRA_TEXT)
        return

    if data == "extra:no":
        context.user_data["extra"] = "Yo'q"
        await send_preview(update, context)
        return

    # Tahrirlash menyusi
    if data == "edit_menu":
        context.user_data["state"] = STATE_EDIT_MENU
        await context.bot.send_message(
            chat_id=chat_id,
            text=bold("Tahrirlash uchun kerakli bo'limni tanlang:"),
            parse_mode="HTML",
            reply_markup=get_edit_menu_keyboard(),
        )
        return

    # Alohida bo'limni tahrirlash
    if data.startswith("edit:"):
        field = data.split(":", 1)[1]
        context.user_data["editing_field"] = field
        if field == "photo":
            await show_step(chat_id, context, STATE_PHOTO)
        elif field == "price":
            await show_step(chat_id, context, STATE_PRICE)
        elif field == "google":
            await show_step(chat_id, context, STATE_GOOGLE)
        elif field == "username":
            await show_step(chat_id, context, STATE_USERNAME)
        elif field == "extra":
            await show_step(chat_id, context, STATE_EXTRA_CHOICE)
        return

    # Kanalga yuborish
    if data == "publish":
        if not context.user_data.get("photo"):
            return
        caption_text = format_ad_caption(context.user_data)
        try:
            await context.bot.send_photo(
                chat_id=CHANNEL_USERNAME,
                photo=context.user_data["photo"],
                caption=bold(caption_text),
                parse_mode="HTML",
            )
            context.user_data.clear()
            await context.bot.send_message(
                chat_id=chat_id,
                text=bold("E'loningiz allaqachon kanalda. Tanlovingiz uchun rahmat!"),
                parse_mode="HTML",
            )
        except Exception as e:
            logger.error(f"Kanalga yuborishda xatolik: {e}")
            await context.bot.send_message(
                chat_id=chat_id,
                text=bold("Kanalga yuborishda xatolik yuz berdi. Bot kanalda admin ekanligini tekshiring."),
                parse_mode="HTML",
            )


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Foydalanuvchi yuborgan rasm va matnlarni qabul qiladi."""
    message = update.message
    if not message:
        return

    chat_id = message.chat_id
    state = context.user_data.get("state")

    # 1. Rasm bosqichi
    if state == STATE_PHOTO:
        if message.photo:
            context.user_data["photo"] = message.photo[-1].file_id
            if context.user_data.get("editing_field") == "photo":
                await send_preview(update, context)
            else:
                await show_step(chat_id, context, STATE_PRICE)
        else:
            await context.bot.send_message(
                chat_id=chat_id,
                text=bold("Kechirasiz, bu yerga faqat rasm yuborishingiz kerak!"),
                parse_mode="HTML",
                reply_markup=get_back_keyboard("start_menu"),
            )
        return

    # 2. Narx bosqichi
    if state == STATE_PRICE:
        if not message.text or contains_link(message.text):
            await context.bot.send_message(
                chat_id=chat_id,
                text=bold("Kechirasiz, bu yerga faqatgina narx kiritishingiz kerak!"),
                parse_mode="HTML",
                reply_markup=get_back_keyboard("photo"),
            )
            return

        context.user_data["price"] = message.text.strip()
        if context.user_data.get("editing_field") == "price":
            await send_preview(update, context)
        else:
            await show_step(chat_id, context, STATE_GOOGLE)
        return

    # 3. Username bosqichi
    if state == STATE_USERNAME:
        if not message.text:
            await context.bot.send_message(
                chat_id=chat_id,
                text=bold("Kechirasiz, bu yerga faqatgina shaxsiy username ingizni kiritishingiz kerak"),
                parse_mode="HTML",
                reply_markup=get_back_keyboard("google"),
            )
            return

        username = message.text.strip()
        # @ bilan boshlanishi shart, bo'sh joy va havolalar bo'lmasligi kerak
        if not re.fullmatch(r"@[A-Za-z0-9_]{4,32}", username):
            await context.bot.send_message(
                chat_id=chat_id,
                text=bold("Kechirasiz, bu yerga faqatgina shaxsiy username ingizni kiritishingiz kerak"),
                parse_mode="HTML",
                reply_markup=get_back_keyboard("google"),
            )
            return

        # Kanal yoki guruh emasligini tekshirish
        try:
            chat_info = await context.bot.get_chat(username)
            if chat_info.type in ("channel", "group", "supergroup"):
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=bold("Kechirasiz, bu yerga faqatgina shaxsiy username ingizni kiritishingiz kerak"),
                    parse_mode="HTML",
                    reply_markup=get_back_keyboard("google"),
                )
                return
        except Exception:
            # Foydalanuvchi username ni get_chat topa olmasa ham format to'g'ri bo'lsa qabul qilinadi
            pass

        context.user_data["username"] = username
        if context.user_data.get("editing_field") == "username":
            await send_preview(update, context)
        else:
            await show_step(chat_id, context, STATE_EXTRA_CHOICE)
        return

    # 4. Qo'shimcha ma'lumot matni bosqichi
    if state == STATE_EXTRA_TEXT:
        if not message.text or contains_link(message.text) or contains_bad_words(message.text):
            await context.bot.send_message(
                chat_id=chat_id,
                text=bold("Kechirasiz, bu yerga ichki tartib qoidalarga zid so'zlar qabul qilinmaydi!!"),
                parse_mode="HTML",
                reply_markup=get_back_keyboard("extra_choice"),
            )
            return

        context.user_data["extra"] = message.text.strip()
        await send_preview(update, context)
        return


def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, message_handler))
    app.run_polling()


if __name__ == "__main__":
    main()
