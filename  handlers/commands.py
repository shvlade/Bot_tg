import logging
from datetime import datetime
from typing import Optional

from telegram import Update, ReplyKeyboardRemove
from telegram.ext import ContextTypes

from database import NotesDB
from keyboards import NotesKeyboards

logger = logging.getLogger(__name__)


import logging
from datetime import datetime
from typing import Optional

from telegram import Update, ReplyKeyboardRemove
from telegram.ext import ContextTypes

from database import NotesDB
from keyboards import NotesKeyboards

logger = logging.getLogger(__name__)


class CommandHandlers:
    def __init__(self, db: NotesDB):
        self.db = db
        self.user_states = {}
        self.user_temp_data = {}

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /start"""
        user = update.effective_user

        # Сбрасываем состояние пользователя
        if user.id in self.user_states:
            del self.user_states[user.id]
        if user.id in self.user_temp_data:
            del self.user_temp_data[user.id]

        welcome_text = (
            f"Привет, {user.first_name}!\n\n"
            "Я бот для управления заметками с напоминаниями.\n\n"
            "Используйте меню ниже или команды:\n"
            "/add - добавить заметку\n"
            "/list - показать заметки\n"
            "/delete - удалить заметку\n"
            "/help - помощь\n"
            "/menu - показать меню"
        )

        await update.message.reply_text(
            welcome_text,
            reply_markup=NotesKeyboards.get_main_menu()
        )

    async def menu_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать меню"""
        user = update.effective_user

        if user.id in self.user_states:
            del self.user_states[user.id]
        if user.id in self.user_temp_data:
            del self.user_temp_data[user.id]

        await update.message.reply_text(
            "Главное меню:",
            reply_markup=NotesKeyboards.get_main_menu()
        )

    async def add_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /add"""
        user = update.effective_user

        if not context.args:
            # Устанавливаем состояние "ожидание текста заметки"
            self.user_states[user.id] = "waiting_note_text"

            await update.message.reply_text(
                "Введите текст заметки:",
                reply_markup=ReplyKeyboardRemove()
            )
            return

        # Простой вариант через аргументы команды
        text = " ".join(context.args)
        await self._save_note(update, context, text)

    async def list_notes_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /list"""
        await self._show_notes_list(update, context)

    async def delete_note_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /delete"""
        if not context.args:
            await update.message.reply_text(
                "Использование: /delete номер_заметки\n"
                "Пример: /delete 1",
                reply_markup=NotesKeyboards.get_main_menu()
            )
            return

        try:
            note_id = int(context.args[0])
            user_id = update.effective_user.id

            if self.db.delete_note(note_id, user_id):
                await update.message.reply_text(
                    f"Заметка #{note_id} удалена.",
                    reply_markup=NotesKeyboards.get_main_menu()
                )
            else:
                await update.message.reply_text(
                    f"Заметка #{note_id} не найдена.",
                    reply_markup=NotesKeyboards.get_main_menu()
                )

        except ValueError:
            await update.message.reply_text(
                "Номер заметки должен быть числом.",
                reply_markup=NotesKeyboards.get_main_menu()
            )
        except Exception as e:
            logger.error(f"Ошибка при удалении: {e}", exc_info=True)
            await update.message.reply_text(
                "Ошибка при удалении заметки",
                reply_markup=NotesKeyboards.get_main_menu()
            )

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /help"""
        await self._show_help(update)

    # Вспомогательные методы
    async def _save_note(self, update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
        """Сохраняет заметку в базу данных (без напоминания)"""
        await self._save_note_with_data(update, context, text, None)

    async def _save_note_with_data(self, update: Update, context: ContextTypes.DEFAULT_TYPE, text: str,
                                   notify_at: Optional[str] = None):
        """Сохраняет заметку с данными"""
        user_id = update.effective_user.id

        try:
            # Добавляем заметку в базу
            note_id = self.db.add_note(user_id, text, notify_at)

            logger.info(f"Заметка #{note_id} сохранена для пользователя {user_id}")

            response = f"Заметка #{note_id} сохранена!\n\nТекст: {text}\n"

            if notify_at:
                try:
                    dt = datetime.strptime(notify_at, "%Y-%m-%d %H:%M:%S")
                    formatted_time = dt.strftime("%d.%m.%Y %H:%M")
                    response += f"Напоминание: {formatted_time}\n\n"
                except:
                    response += f"Напоминание: {notify_at}\n\n"

            response += "Заметка успешно сохранена."

            await update.message.reply_text(
                response,
                reply_markup=NotesKeyboards.get_main_menu()
            )

        except Exception as e:
            logger.error(f"Ошибка при сохранении заметки: {e}", exc_info=True)
            await update.message.reply_text(
                f"Не удалось сохранить заметку.\n"
                f"Ошибка: {str(e)[:100]}",
                reply_markup=NotesKeyboards.get_main_menu()
            )

    async def _show_notes_list(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать список заметок"""
        user_id = update.effective_user.id

        try:
            notes = self.db.get_notes(user_id)

            if not notes:
                await update.message.reply_text(
                    "У вас пока нет заметок.\n"
                    "Нажмите 'Добавить заметку' чтобы создать первую.",
                    reply_markup=NotesKeyboards.get_main_menu()
                )
                return

            # Формируем текст со списком заметок
            text = "Ваши заметки:\n\n"
            for i, (note_id, note_text, notify_at) in enumerate(notes[:10], 1):
                line = f"{note_id}. {note_text}"
                if notify_at:
                    try:
                        dt = datetime.strptime(notify_at, "%Y-%m-%d %H:%M:%S")
                        formatted_time = dt.strftime("%d.%m.%Y %H:%M")
                        line += f" (напомнить: {formatted_time})"
                    except:
                        line += f" (напомнить: {notify_at})"
                text += line + "\n\n"

            if len(notes) > 10:
                text += f"... и еще {len(notes) - 10} заметок\n\n"

            text += f"Всего заметок: {len(notes)}\n"
            text += "Используйте /delete [номер] чтобы удалить заметку"

            await update.message.reply_text(
                text,
                reply_markup=NotesKeyboards.get_main_menu()
            )

        except Exception as e:
            logger.error(f"Ошибка при получении заметок: {e}", exc_info=True)
            await update.message.reply_text(
                "Ошибка при получении списка заметок",
                reply_markup=NotesKeyboards.get_main_menu()
            )

    async def _show_help(self, update: Update):
        """Показать справку"""
        help_text = (
            "Справка по использованию бота:\n\n"
            "1. Добавить заметку:\n"
            "   - Нажмите 'Добавить заметку' или используйте /add\n"
            "   - Введите текст заметки\n"
            "   - При необходимости установите напоминание\n\n"
            "2. Просмотреть заметки:\n"
            "   - Нажмите 'Мои заметки' или используйте /list\n\n"
            "3. Удалить заметку:\n"
            "   - Используйте /delete номер_заметки\n"
            "   - Пример: /delete 1\n\n"
            "4. Поиск заметок:\n"
            "   - Нажмите 'Поиск заметок'\n"
            "   - Введите текст для поиска\n\n"
            "5. Статистика:\n"
            "   - Нажмите 'Статистика' для просмотра\n\n"
            "Формат даты для напоминаний: ДД.ММ.ГГГГ ЧЧ:ММ\n"
            "Пример: 13.12.2025 10:30"
        )

        await update.message.reply_text(
            help_text,
            reply_markup=NotesKeyboards.get_main_menu()
        )