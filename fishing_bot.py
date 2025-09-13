import os
import gspread
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ConversationHandler, filters, ContextTypes
from geopy.distance import geodesic

# ===== Настройки =====
BOT_TOKEN = os.getenv("8457234047:AAELkDkz6XZdqRuUgUiF-cAubykjJzoxjC8")  # токен бота
GSHEET_URL = "https://docs.google.com/spreadsheets/d/1-S6waz-O30PYvOo9e7cUzGvM8Wdi1_GBvOOcPa6EIcY/edit?usp=sharing"

FISH, LAT, LON, LOCATION, BAIT, NOTES = range(6)

# Подключение к таблице (открытая для редактирования)
gc = gspread.service_account()  # временно для открытой таблицы используем авторизацию через gspread без json
sh = gspread.service_account().open_by_url(GSHEET_URL)
sheet = sh.sheet1

# ===== Команды =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я бот-рыболов.\n"
        "/findfish - найти места для рыбы\n"
        "/addplace - добавить новое место"
    )

# --- FINDFISH ---
async def findfish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Введите вид рыбы:")
    return FISH

async def get_fish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["fish"] = update.message.text
    await update.message.reply_text("Отправьте свою геолокацию (или напишите 'нет'):")
    return LAT

async def get_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.location:
        user_coords = (update.message.location.latitude, update.message.location.longitude)
    else:
        user_coords = None

    fish = context.user_data["fish"]
    data = sheet.get_all_records()
    matches = []
    for row in data:
        if row["Fish"].lower() == fish.lower():
            if user_coords and row["Latitude"] and row["Longitude"]:
                place_coords = (float(row["Latitude"]), float(row["Longitude"]))
                distance = geodesic(user_coords, place_coords).km
            else:
                distance = None
            matches.append((row, distance))

    if not matches:
        await update.message.reply_text("По этой рыбе мест не найдено.")
    else:
        matches.sort(key=lambda x: x[1] if x[1] is not None else 999)
        msg = ""
        for row, dist in matches[:5]:
            msg += f"🏞 {row['Location']}\nПриманка: {row['Bait']}\nЗаметки: {row['Notes']}\n"
            if dist:
                msg += f"Расстояние: {dist:.1f} км\n"
            msg += "---------\n"
        await update.message.reply_text(msg)
    return ConversationHandler.END

# --- ADDPLACE ---
async def addplace(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Введите вид рыбы для нового места:")
    return FISH

async def get_fish_add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["fish"] = update.message.text
    await update.message.reply_text("Введите название водоёма:")
    return LOCATION

async def get_location_add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["location"] = update.message.text
    await update.message.reply_text("Введите широту:")
    return LAT

async def get_lat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["lat"] = update.message.text
    await update.message.reply_text("Введите долготу:")
    return LON

async def get_lon(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["lon"] = update.message.text
    await update.message.reply_text("Введите приманку:")
    return BAIT

async def get_bait_add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["bait"] = update.message.text
    await update.message.reply_text("Введите заметки:")
    return NOTES

async def get_notes_add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["notes"] = update.message.text
    # Добавляем в Google Sheets
    sheet.append_row([
        context.user_data["fish"],
        context.user_data["location"],
        context.user_data["lat"],
        context.user_data["lon"],
        context.user_data["bait"],
        context.user_data["notes"],
        update.message.from_user.username
    ])
    await update.message.reply_text("✅ Место добавлено!")
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Действие отменено.")
    return ConversationHandler.END

# ===== MAIN =====
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    conv_find = ConversationHandler(
        entry_points=[CommandHandler("findfish", findfish)],
        states={
            FISH: [MessageHandler(filters.TEXT, get_fish)],
            LAT: [MessageHandler(filters.TEXT | filters.LOCATION, get_location)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )

    conv_add = ConversationHandler(
        entry_points=[CommandHandler("addplace", addplace)],
        states={
            FISH: [MessageHandler(filters.TEXT, get_fish_add)],
            LOCATION: [MessageHandler(filters.TEXT, get_location_add)],
            LAT: [MessageHandler(filters.TEXT, get_lat)],
            LON: [MessageHandler(filters.TEXT, get_lon)],
            BAIT: [MessageHandler(filters.TEXT, get_bait_add)],
            NOTES: [MessageHandler(filters.TEXT, get_notes_add)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )

    app.add_handler(CommandHandler("start", lambda u,c: u.message.reply_text("Привет! Используй /findfish или /addplace")))
    app.add_handler(conv_find)
    app.add_handler(conv_add)

    print("Бот запущен...")
    app.run_polling()

if __name__ == "__main__":
    main()
