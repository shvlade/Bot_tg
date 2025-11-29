# bot.py
import logging
import os
from datetime import datetime
from collections import defaultdict

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes
)

load_dotenv()

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


class TelegramBot:
    def __init__(self, token: str):
        self.application = Application.builder().token(token).build()
        self.statistics = {
            'total_messages': 0,
            'users': defaultdict(int),
            'commands': defaultdict(int),
            'active_users': set(),
            'start_time': None
        }
        self.is_active = False
        self.setup_handlers()

    def setup_handlers(self):
        """Настройка обработчиков команд и сообщений"""

        # Обработчик команды /start
        self.application.add_handler(CommandHandler("start", self.start_command))

        # Обработчик команды /help
        self.application.add_handler(CommandHandler("help", self.help_command))

        # Обработчик команды /stats
        self.application.add_handler(CommandHandler("stats", self.stats_command))

        # Обработчик текстовых сообщений
        self.application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self.echo_message)
        )

        # Обработчик ошибок
        self.application.add_error_handler(self.error_handler)

    def update_statistics(self, update: Update, message_type: str = "message"):
        """Обновление статистики"""
        if not self.is_active:
            return

        user_id = update.effective_user.id
        username = update.effective_user.first_name

        self.statistics['total_messages'] += 1
        self.statistics['users'][username] += 1
        self.statistics['commands'][message_type] += 1
        self.statistics['active_users'].add(user_id)

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /start"""
        if not self.is_active:
            self.is_active = True
            self.statistics['start_time'] = datetime.now()
            print("Бот активирован и начал сбор статистики!")

        user = update.effective_user
        self.update_statistics(update, "start")

        welcome_text = f"""
Привет, {user.first_name}! 

Я демонстрационный бот. Вот что я умею:
/start - начать работу
/help - помощь  
/stats - показать статистику
        """
        await update.message.reply_text(welcome_text)

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /help"""
        self.update_statistics(update, "help")

        help_text = """
Доступные команды:

/start - Начать работу с ботом
/help - Получить справку
/stats - Показать статистику сообщений

Просто отправь мне любое сообщение, и я его повторю!
        """
        await update.message.reply_text(help_text)

    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать статистику сообщений"""
        if not self.is_active:
            await update.message.reply_text("Бот не активирован. Используйте /start для начала работы.")
            return

        self.update_statistics(update, "stats")

        stats = self.statistics
        uptime = datetime.now() - stats['start_time'] if stats['start_time'] else "Неизвестно"

        stats_text = f"""
 **Статистика бота**

 Всего сообщений: {stats['total_messages']}
 Уникальных пользователей: {len(stats['active_users'])}
 Время работы: {uptime}

**Топ пользователей:**
"""

        top_users = sorted(stats['users'].items(), key=lambda x: x[1], reverse=True)[:5]
        for i, (user, count) in enumerate(top_users, 1):
            stats_text += f"{i}. {user}: {count} сообщений\n"

        stats_text += f"\n**Команды:**\n"
        for command, count in stats['commands'].items():
            stats_text += f"{command}: {count}\n"

        await update.message.reply_text(stats_text)

    async def echo_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Эхо-ответ на текстовые сообщения"""
        if not self.is_active:
            await update.message.reply_text("Бот не активирован. Используйте /start для начала работы.")
            return

        self.update_statistics(update, "text_message")

        user_message = update.message.text
        response = f"Вы сказали: {user_message}"
        await update.message.reply_text(response)

    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка ошибок"""
        logger.error(f"Ошибка: {context.error}")

    def get_detailed_stats(self):
        """Получить детальную статистику (для отладки)"""
        return {
            'is_active': self.is_active,
            'statistics': dict(self.statistics),
            'active_users_count': len(self.statistics['active_users'])
        }

    def run(self):
        """Запуск бота"""
        print("Бот запущен...")
        print("Для начала работы пользователь должен отправить команду /start")
        self.application.run_polling()


if __name__ == "__main__":
    # Получаем токен из переменных окружения
    BOT_TOKEN = os.getenv("BOT_TOKEN")

    if not BOT_TOKEN:
        print("Ошибка: BOT_TOKEN не установлен!")
        exit(1)

    bot = TelegramBot(BOT_TOKEN)
    bot.run()