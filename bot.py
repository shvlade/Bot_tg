# bot.py
import os
import logging
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardRemove
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
    CallbackQueryHandler,
)

from database import NotesDB
from keyboards import NotesKeyboards

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Состояния пользователей
user_states = {}
# Временное хранение данных для заметок
user_temp_data = {}


class NotesBot:
    def __init__(self, token: str):
        self.app = Application.builder().token(token).build()
        self.db = NotesDB()

        self._setup_handlers()
        self._setup_jobs()

    def _setup_handlers(self):
        """Настраиваем обработчики команд"""
        # Команды
        self.app.add_handler(CommandHandler("start", self.start_command))
        self.app.add_handler(CommandHandler("add", self.add_command))
        self.app.add_handler(CommandHandler("list", self.list_notes_command))
        self.app.add_handler(CommandHandler("delete", self.delete_note_command))
        self.app.add_handler(CommandHandler("help", self.help_command))
        self.app.add_handler(CommandHandler("menu", self.menu_command))

        # Обработчики текстовых сообщений (кнопки меню)
        self.app.add_handler(MessageHandler(filters.Text(["Добавить заметку"]), self.add_note_button))
        self.app.add_handler(MessageHandler(filters.Text(["Мои заметки"]), self.list_notes_button))
        self.app.add_handler(MessageHandler(filters.Text(["Поиск заметок"]), self.search_notes_button))
        self.app.add_handler(MessageHandler(filters.Text(["Статистика"]), self.stats_button))
        self.app.add_handler(MessageHandler(filters.Text(["Помощь"]), self.help_button))
        self.app.add_handler(MessageHandler(filters.Text(["Назад"]), self.back_button))

        # Обработчик текста для добавления заметок
        self.app.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND & ~filters.Text([
                "Добавить заметку", "Мои заметки", "Поиск заметок",
                "Статистика", "Помощь", "Назад"
            ]),
            self.handle_text_input
        ))

        # Обработчики callback-запросов (inline кнопки)
        self.app.add_handler(CallbackQueryHandler(self.button_callback))

        # Обработчик ошибок
        self.app.add_error_handler(self.error_handler)

    def _setup_jobs(self):
        """Настраиваем фоновые задачи"""
        try:
            if hasattr(self.app, 'job_queue') and self.app.job_queue:
                self.app.job_queue.run_repeating(
                    self.check_reminders_job,
                    interval=60.0,
                    first=10.0
                )
                logger.info("JobQueue настроен")
        except Exception as e:
            logger.error(f"Ошибка JobQueue: {e}")

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /start"""
        user = update.effective_user

        # Сбрасываем состояние пользователя
        if user.id in user_states:
            del user_states[user.id]
        if user.id in user_temp_data:
            del user_temp_data[user.id]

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

        # Сбрасываем состояние пользователя
        if user.id in user_states:
            del user_states[user.id]
        if user.id in user_temp_data:
            del user_temp_data[user.id]

        await update.message.reply_text(
            "Главное меню:",
            reply_markup=NotesKeyboards.get_main_menu()
        )

    async def add_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /add"""
        user = update.effective_user

        if not context.args:
            # Устанавливаем состояние "ожидание текста заметки"
            user_states[user.id] = "waiting_note_text"

            await update.message.reply_text(
                "Введите текст заметки:",
                reply_markup=ReplyKeyboardRemove()
            )
            return

        # Простой вариант через аргументы команды
        text = " ".join(context.args)
        await self._save_note(update, context, text)

    async def add_note_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка кнопки 'Добавить заметку'"""
        user = update.effective_user

        # Устанавливаем состояние "ожидание текста заметки"
        user_states[user.id] = "waiting_note_text"

        await update.message.reply_text(
            "Введите текст заметки:",
            reply_markup=ReplyKeyboardRemove()
        )

    async def handle_text_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка текстового ввода"""
        user = update.effective_user
        text = update.message.text

        logger.info(f"Пользователь {user.id} ввел: '{text}' (состояние: {user_states.get(user.id, 'нет')})")

        # Проверяем состояние пользователя
        if user.id in user_states:
            state = user_states[user.id]

            if state == "waiting_note_text":
                # Сохраняем текст заметки во временные данные
                user_temp_data[user.id] = {"text": text}

                # Предлагаем установить напоминание
                await update.message.reply_text(
                    f"Текст заметки: {text}\n\n"
                    "Хотите установить напоминание?",
                    reply_markup=NotesKeyboards.get_reminder_options()
                )

                # Меняем состояние на ожидание выбора напоминания
                user_states[user.id] = "waiting_reminder_choice"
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
                    if user.id in user_temp_data:
                        user_temp_data[user.id]["notify_at"] = parsed_date.strftime("%Y-%m-%d %H:%M:%S")

                    # Получаем текст заметки из временных данных
                    note_text = user_temp_data[user.id].get("text", "")
                    notify_at = user_temp_data[user.id].get("notify_at")

                    # Сохраняем заметку
                    await self._save_note_with_data(update, context, note_text, notify_at)

                    # Сбрасываем состояние
                    del user_states[user.id]
                    del user_temp_data[user.id]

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
                del user_states[user.id]
                return

        # Если состояние не установлено, просто показываем меню
        await update.message.reply_text(
            "Я не понял ваше сообщение.\n"
            "Используйте меню или команды.",
            reply_markup=NotesKeyboards.get_main_menu()
        )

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

    async def _save_note(self, update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
        """Сохраняет заметку в базу данных (без напоминания)"""
        await self._save_note_with_data(update, context, text, None)

    async def list_notes_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /list"""
        await self._show_notes_list(update, context)

    async def list_notes_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка кнопки 'Мои заметки'"""
        await self._show_notes_list(update, context)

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

    async def search_notes_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка кнопки 'Поиск заметок'"""
        user = update.effective_user

        # Устанавливаем состояние "ожидание текста для поиска"
        user_states[user.id] = "waiting_search_text"

        await update.message.reply_text(
            "Введите текст для поиска:",
            reply_markup=NotesKeyboards.get_back_button()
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

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /help"""
        await self._show_help(update)

    async def help_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка кнопки 'Помощь'"""
        await self._show_help(update)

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

    async def back_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка кнопки 'Назад'"""
        user = update.effective_user

        # Сбрасываем состояние пользователя
        if user.id in user_states:
            del user_states[user.id]
        if user.id in user_temp_data:
            del user_temp_data[user.id]

        await update.message.reply_text(
            "Возвращаемся в главное меню:",
            reply_markup=NotesKeyboards.get_main_menu()
        )

    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка нажатий на inline кнопки"""
        query = update.callback_query
        await query.answer()

        data = query.data
        user_id = query.from_user.id

        logger.info(f"Пользователь {user_id} нажал кнопку: {data}")

        if data.startswith("remind_"):
            await self._handle_reminder_callback(query, user_id, data)
        elif data.startswith("confirm_"):
            await self._handle_confirmation_callback(query, data)
        elif data.startswith("cancel_"):
            await query.edit_message_text("Действие отменено.")
        elif data == "date_custom":
            # Пользователь выбрал "Своя дата"
            await self._handle_custom_date(query, user_id)
        else:
            await query.edit_message_text(f"Выбрано: {data}")

    async def _handle_reminder_callback(self, query, user_id: int, data: str):
        """Обработка callback для напоминаний"""
        if data == "remind_1h":
            await self._save_note_from_temp(query, user_id, "1h")
        elif data == "remind_3h":
            await self._save_note_from_temp(query, user_id, "3h")
        elif data == "remind_tomorrow":
            await self._save_note_from_temp(query, user_id, "tomorrow")
        elif data == "remind_week":
            await self._save_note_from_temp(query, user_id, "week")
        elif data == "remind_custom":
            await query.edit_message_text(
                "Выберите дату:",
                reply_markup=NotesKeyboards.get_quick_dates()
            )
        elif data == "remind_none":
            await self._save_note_from_temp(query, user_id, None)

    async def _save_note_from_temp(self, query, user_id: int, reminder_type: Optional[str]):
        """Сохраняет заметку из временных данных с напоминанием"""
        if user_id not in user_temp_data:
            await query.edit_message_text(
                "Ошибка: данные заметки не найдены.\n"
                "Попробуйте создать заметку заново.",
                reply_markup=NotesKeyboards.get_main_menu()
            )
            return

        note_text = user_temp_data[user_id].get("text", "")

        if reminder_type is None:
            # Без напоминания
            notify_at = None
        else:
            # Вычисляем дату напоминания
            now = datetime.now()
            if reminder_type == "1h":
                remind_time = now.replace(minute=0, second=0, microsecond=0)
                remind_time = remind_time.replace(hour=remind_time.hour + 1)
                if remind_time <= now:
                    remind_time = remind_time.replace(hour=remind_time.hour + 1)
            elif reminder_type == "3h":
                remind_time = now.replace(minute=0, second=0, microsecond=0)
                remind_time = remind_time.replace(hour=remind_time.hour + 3)
                if remind_time <= now:
                    remind_time = remind_time.replace(hour=remind_time.hour + 3)
            elif reminder_type == "tomorrow":
                remind_time = (now.replace(hour=9, minute=0, second=0, microsecond=0)
                               .replace(day=now.day + 1))
            elif reminder_type == "week":
                remind_time = (now.replace(hour=9, minute=0, second=0, microsecond=0)
                               .replace(day=now.day + 7))
            else:
                remind_time = now

            notify_at = remind_time.strftime("%Y-%m-%d %H:%M:%S")

        # Сохраняем заметку
        try:
            note_id = self.db.add_note(user_id, note_text, notify_at)

            response = f"Заметка #{note_id} сохранена!\n\nТекст: {note_text}\n"

            if notify_at:
                dt = datetime.strptime(notify_at, "%Y-%m-%d %H:%M:%S")
                formatted_time = dt.strftime("%d.%m.%Y %H:%M")
                response += f"Напоминание: {formatted_time}\n\n"

            response += "Заметка успешно сохранена."

            await query.edit_message_text(response)

            # Сбрасываем временные данные
            if user_id in user_temp_data:
                del user_temp_data[user_id]
            if user_id in user_states:
                del user_states[user_id]

        except Exception as e:
            logger.error(f"Ошибка при сохранении: {e}")
            await query.edit_message_text(f"Ошибка при сохранении: {str(e)}")

    async def _handle_custom_date(self, query, user_id: int):
        """Обработка выбора своей даты"""
        # Устанавливаем состояние ожидания даты
        user_states[user_id] = "waiting_reminder_date"

        await query.edit_message_text(
            "Введите дату и время для напоминания:\n"
            "Формат: ДД.ММ.ГГГГ ЧЧ:ММ\n"
            "Пример: 13.12.2025 10:30\n\n"
        )

    async def _handle_confirmation_callback(self, query, data: str):
        """Обработка callback для подтверждения"""
        parts = data.split("_")
        if len(parts) >= 3:
            action = parts[1]
            note_id = parts[2]

            if action == "delete":
                await query.edit_message_text(f"Заметка #{note_id} удалена")
            elif action == "edit":
                await query.edit_message_text(f"Заметка #{note_id} будет изменена")

    async def check_reminders_job(self, context: ContextTypes.DEFAULT_TYPE):
        """Фоновая задача для проверки напоминаний"""
        try:
            reminders = self.db.get_due_reminders()

            for note_id, user_id, text in reminders:
                try:
                    await context.bot.send_message(
                        chat_id=user_id,
                        text=f"Напоминание:\n{text}"
                    )
                    self.db.remove_reminder(note_id)
                    logger.info(f"Отправлено напоминание #{note_id}")

                except Exception as e:
                    logger.error(f"Ошибка отправки: {e}")

        except Exception as e:
            logger.error(f"Ошибка в check_reminders: {e}")

    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик ошибок"""
        logger.error(f"Ошибка бота: {context.error}")

        try:
            if update and update.message:
                await update.message.reply_text(
                    "Произошла ошибка. Попробуйте еще раз.",
                    reply_markup=NotesKeyboards.get_main_menu()
                )
        except:
            pass

    def run(self):
        """Запуск бота"""
        logger.info("Бот запущен")
        print("=" * 50)
        print("БОТ С КЛАВИАТУРАМИ ЗАПУЩЕН")
        print("=" * 50)
        print("Как использовать:")
        print("1. Отправьте /start для начала")
        print("2. Нажмите 'Добавить заметку'")
        print("3. Введите текст заметки")
        print("4. Выберите опцию напоминания")
        print("5. При выборе 'Своя дата' введите дату в формате ДД.ММ.ГГГГ ЧЧ:ММ")
        print("=" * 50)
        self.app.run_polling()


if __name__ == "__main__":
    token = os.getenv("BOT_TOKEN")

    if not token:
        print("ОШИБКА: BOT_TOKEN не найден")
        print("Создайте файл .env со строкой:")
        print("BOT_TOKEN=ваш_токен_от_BotFather")
        exit(1)

    bot = NotesBot(token)
    bot.run()