async def custom_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка пользовательской команды"""
    await update.message.reply_text("Это пользовательская команда!")

# Регистрация
application.add_handler(CommandHandler("custom", custom_command))