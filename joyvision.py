from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# --- настройки ---
TOKEN = "7922881773:AAEb103v0cQO3R9RMykseLoeWzJr_0ERkIk"
OWNER_ID = 7668704684  # твой Telegram ID

# список стран
COUNTRIES = [
    "Дания", "Нидерланды", "Армения", "Словения", "Финляндия", "Мальта",
    "Великобритания", "Грузия", "Украина", "Хорватия", "Латвия"
]

# фиксированные баллы, которые можно распределять
POINTS = list(range(11, 0, -1))  # 11,10,9,...,1

# хранилище голосов
user_votes = {}      # {user_id: {"votes": {}, "available": []}}
global_votes = {c: 0 for c in COUNTRIES}

# статус голосования
voting_open = False

# --- команды ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton("Проголосовать", callback_data="vote_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "👋 Привет! Я бот для голосования в конкурсе *Joy Vision*.\n"
        "Нажми кнопку ниже, чтобы проголосовать.",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

# --- меню голосования ---
async def vote_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    global voting_open
    if not voting_open:
        await query.edit_message_text("🚫 Голосование сейчас закрыто.")
        return

    user_id = query.from_user.id
    if user_id not in user_votes:
        user_votes[user_id] = {"votes": {}, "available": POINTS.copy()}

    await show_vote_menu(query, user_votes[user_id])

async def show_vote_menu(query, user_state):
    votes = user_state["votes"]
    available = user_state["available"]

    text = "⚖️ Распределите баллы (каждое число можно дать только одной стране):\n\n"
    for c in COUNTRIES:
        points = votes.get(c, 0)
        text += f"{c}: {points}\n"
    text += f"\nДоступные баллы: {available}"

    keyboard = []
    for c in COUNTRIES:
        keyboard.append([InlineKeyboardButton(f"{c} → Выбрать балл", callback_data=f"choose_{c}")])
    keyboard.append([InlineKeyboardButton("✅ Отправить", callback_data="submit")])

    await query.edit_message_text(
        text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown"
    )

# --- обработка нажатий ---
async def vote_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id

    if user_id not in user_votes:
        user_votes[user_id] = {"votes": {}, "available": POINTS.copy()}

    user_state = user_votes[user_id]
    votes = user_state["votes"]
    available = user_state["available"]
    data = query.data

    # выбор балла для конкретной страны
    if data.startswith("choose_"):
        country = data[7:]
        # создаём кнопки доступных баллов
        keyboard = []
        for p in available:
            keyboard.append([InlineKeyboardButton(f"{p}", callback_data=f"give_{country}_{p}")])
        keyboard.append([InlineKeyboardButton("⬅ Назад", callback_data="vote_menu")])
        await query.edit_message_text(
            f"Выберите балл для {country}:\n\nДоступные: {available}",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    # установка балла
    elif data.startswith("give_"):
        _, country, point = data.split("_")
        point = int(point)

        if point in available:
            # если уже голосовали за эту страну, возвращаем старый балл
            if country in votes:
                old = votes[country]
                if old != point:  # не возвращаем тот же самый балл
                    available.append(old)
                    available.sort(reverse=True)

            votes[country] = point
            available.remove(point)

        await show_vote_menu(query, user_state)
        return

    # отправка голосов
    elif data == "submit":
        if len(votes) == len(POINTS):
            for c, p in votes.items():
                global_votes[c] += p
            del user_votes[user_id]
            await query.edit_message_text("🎉 Спасибо! Твой голос учтён.")
        else:
            await query.answer(f"⚠️ Нужно распределить все баллы: {POINTS}", show_alert=True)
        return

    # возврат в главное меню
    elif data == "vote_menu":
        await show_vote_menu(query, user_state)
        return

# --- команды владельца ---
async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return
    text = "📊 Статистика голосов:\n\n"
    for c, v in global_votes.items():
        text += f"{c}: {v}\n"
    await update.message.reply_text(text)

async def sbross(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return
    global global_votes, user_votes
    global_votes = {c: 0 for c in COUNTRIES}
    user_votes = {}
    await update.message.reply_text("♻️ Все голоса сброшены.")

async def open_voting(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return
    global voting_open
    voting_open = True
    await update.message.reply_text("✅ Голосование открыто!")

async def close_voting(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return
    global voting_open
    voting_open = False
    await update.message.reply_text("🚫 Голосование закрыто!")

# --- запуск ---
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("sbross", sbross))
    app.add_handler(CommandHandler("open", open_voting))
    app.add_handler(CommandHandler("close", close_voting))
    app.add_handler(CallbackQueryHandler(vote_menu, pattern="^vote_menu$"))
    app.add_handler(CallbackQueryHandler(vote_action))

    print("Бот запущен...")
    app.run_polling()

if __name__ == "__main__":
    main()