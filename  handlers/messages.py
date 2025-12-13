import logging
from datetime import datetime
from typing import Optional

from telegram import Update, ReplyKeyboardRemove
from telegram.ext import ContextTypes, filters

from database import NotesDB
from keyboards import NotesKeyboards

logger = logging.getLogger(__name__)


class MessageHandlers:
    def __init__(self, db: NotesDB, command_handlers):
        self.db = db
        self.command_handlers = command_handlers
        self.user_states = command_handlers.user_states
        self.user_temp_data = command_handlers.user_temp_data

    async def add_note_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка кнопки 'Добавить заметку'"""
        user = update.effective_user

        # Устанавливаем состояние "ожидание текста заметки"
        self.user_states[user.id] = "waiting_note_text"

        await update.message.reply_text(
            "Введите текст заметки:",
            reply_markup=ReplyKeyboardRemove()
        )

    async def list_notes_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка кнопки 'Мои заметки'"""
        await self.command_handlers._show_notes_list(update, context)

    async def search_notes_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка кнопки 'Поиск заметок'"""
        user = update.effective_user

        # Устанавливаем состояние "ожидание текста для поиска"
        self.user_states[user.id] = "waiting_search_text"

        await update.message.reply_text(
            "Введите текст для поиска:",
            reply_markup=NotesKeyboards.get_back_button()
        )

    async def stats_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка кнопки 'Статистика'"""
        user_id = update.effective_user.id

        try:
            notes = self.db.get_notes(user_id)

            total_notes = len(notes)
            notes_with_reminders = sum(1 for _, _, notify_at in notes if notify_at)

            text = f"Статистика:\n\n"
            text += f"Всего заметок: {total_notes}\n"
            text += f"С напоминаниями: {notes_with_reminders}\n"
            text += f"Без напоминаний: {total_notes - notes_with_reminders}\n\n"

            if total_notes > 0:
                # Последняя заметка
                last_note = notes[0] if notes else None
                if last_note:
                    text += f"Последняя заметка: #{last_note[0]}\n"

            await update.message.reply_text(
                text,
                reply_markup=NotesKeyboards.get_main_menu()
            )

        except Exception as e:
            logger.error(f"Ошибка при получении статистики: {e}", exc_info=True)
            await update.message.reply_text(
                "Ошибка при получении статистики",
                reply_markup=NotesKeyboards.get_main_menu()
            )

    async def help_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка кнопки 'Помощь'"""
        await self.command_handlers._show_help(update)

    async def back_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка кнопки 'Назад'"""
        user = update.effective_user

        # Сбрасываем состояние пользователя
        if user.id in self.user_states:
            del self.user_states[user.id]
        if user.id in self.user_temp_data:
            del self.user_temp_data[user.id]

        await update.message.reply_text(
            "Возвращаемся в главное меню:",
            reply_markup=NotesKeyboards.get_main_menu()
        )

    async def handle_text_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка текстового ввода"""
        user = update.effective_user
        text = update.message.text

        logger.info(f"Пользователь {user.id} ввел: '{text}' (состояние: {self.user_states.get(user.id, 'нет')})")

        # Проверяем состояние пользователя
        if user.id in self.user_states:
            state = self.user_states[user.id]

            if state == "waiting_note_text":
                # Сохраняем текст заметки во временные данные
                self.user_temp_data[user.id] = {"text": text}

                # Предлагаем установить напоминание
                await update.message.reply_text(
                    f"Текст заметки: {text}\n\n"
                    "Хотите установить напоминание?",
                    reply_markup=NotesKeyboards.get_reminder_options()
                )

                # Меняем состояние на ожидание выбора напоминания
                self.user_states[user.id] = "waiting_reminder_choice"
                return

            elif state == "waiting_reminder_date":
                # Пользователь ввел дату для напоминания
                try:
                    # Пробуем разные форматы даты
                    date_formats = [
                        "%d.%m.%Y %H:%M",  # 13.12.2025 10:30
                        "%Y-%m-%d %H:%M",  # 2025-12-13 10:30
                        "%d/%m/%Y %H:%M",  # 13/12/2025 10:30
                        "%d.%m.%Y %H:%M:%S",  # 13.12.2025 10:30:00
                    ]

                    parsed_date = None
                    for fmt in date_formats:
                        try:
                            parsed_date = datetime.strptime(text, fmt)
                            break
                        except ValueError:
                            continue

                    if parsed_date is None:
                        await update.message.reply_text(
                            "Неверный формат даты.\n"
                            "Используйте: ДД.ММ.ГГГГ ЧЧ:ММ\n"
                            "Пример: 13.12.2025 10:30\n\n"
                            "Попробуйте еще раз:"
                        )
                        return

                    # Проверяем что дата в будущем
                    if parsed_date <= datetime.now():
                        await update.message.reply_text(
                            "Дата должна быть в будущем.\n"
                            "Проверьте правильность даты и попробуйте еще раз:"
                        )
                        return

                    # Сохраняем дату во временные данные
                    if user.id in self.user_temp_data:
                        self.user_temp_data[user.id]["notify_at"] = parsed_date.strftime("%Y-%m-%d %H:%M:%S")

                    # Получаем текст заметки из временных данных
                    note_text = self.user_temp_data[user.id].get("text", "")
                    notify_at = self.user_temp_data[user.id].get("notify_at")

                    # Сохраняем заметку
                    await self.command_handlers._save_note_with_data(update, context, note_text, notify_at)

                    # Сбрасываем состояние
                    del self.user_states[user.id]
                    del self.user_temp_data[user.id]

                except Exception as e:
                    logger.error(f"Ошибка при обработке даты: {e}")
                    await update.message.reply_text(
                        f"Ошибка: {str(e)}\n\n"
                        "Попробуйте еще раз:"
                    )
                return

            elif state == "waiting_search_text":
                # Обработка поиска
                await self._handle_search(update, context, text)
                del self.user_states[user.id]
                return

        # Если состояние не установлено, просто показываем меню
        await update.message.reply_text(
            "Я не понял ваше сообщение.\n"
            "Используйте меню или команды.",
            reply_markup=NotesKeyboards.get_main_menu()
        )

    async def _handle_search(self, update: Update, context: ContextTypes.DEFAULT_TYPE, search_text: str):
        """Обработка поиска заметок"""
        user_id = update.effective_user.id

        try:
            # Получаем все заметки пользователя
            all_notes = self.db.get_notes(user_id)

            # Фильтруем по тексту
            found_notes = []
            for note_id, note_text, notify_at in all_notes:
                if search_text.lower() in note_text.lower():
                    found_notes.append((note_id, note_text, notify_at))

            if not found_notes:
                await update.message.reply_text(
                    f"По запросу '{search_text}' ничего не найдено.",
                    reply_markup=NotesKeyboards.get_main_menu()
                )
                return

            # Показываем найденные заметки
            text = f"Найдено заметок: {len(found_notes)}\n\n"

            for i, (note_id, note_text, notify_at) in enumerate(found_notes[:10], 1):
                line = f"{note_id}. {note_text}"
                if notify_at:
                    try:
                        dt = datetime.strptime(notify_at, "%Y-%m-%d %H:%M:%S")
                        formatted_time = dt.strftime("%d.%m.%Y %H:%M")
                        line += f" (напомнить: {formatted_time})"
                    except:
                        line += f" (напомнить: {notify_at})"
                text += line + "\n\n"

            if len(found_notes) > 10:
                text += f"... и еще {len(found_notes) - 10} заметок\n\n"

            await update.message.reply_text(
                text,
                reply_markup=NotesKeyboards.get_main_menu()
            )

        except Exception as e:
            logger.error(f"Ошибка при поиске: {e}", exc_info=True)
            await update.message.reply_text(
                "Ошибка при поиске заметок",
                reply_markup=NotesKeyboards.get_main_menu()
            )