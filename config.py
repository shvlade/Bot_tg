# config.py
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Класс для хранения конфигурации бота"""

    # Токен бота
    BOT_TOKEN = os.getenv("BOT_TOKEN")

    # ID администратора (опционально)
    ADMIN_ID = int(os.getenv("ADMIN_ID", 0))

    # Настройки базы данных
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///bot.db")


    @classmethod
    def validate(cls):
        """Проверка обязательных настроек"""
        if not cls.BOT_TOKEN:
            raise ValueError("BOT_TOKEN не установлен в переменных окружения")

