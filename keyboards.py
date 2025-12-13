# keyboards.py
from telegram import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from typing import List, Optional
from datetime import datetime, timedelta


class NotesKeyboards:
    """Класс для создания клавиатур бота заметок"""

    @staticmethod
    def get_main_menu() -> ReplyKeyboardMarkup:
        """Главное меню"""
        keyboard = [
            [KeyboardButton("Добавить заметку")],
            [KeyboardButton("Мои заметки"), KeyboardButton("Поиск заметок")],
            [KeyboardButton("Статистика"), KeyboardButton("Помощь")]
        ]
        return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)

    @staticmethod
    def get_back_button() -> ReplyKeyboardMarkup:
        """Клавиатура с кнопкой Назад"""
        keyboard = [[KeyboardButton("Назад")]]
        return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

    @staticmethod
    def get_note_actions(note_id: int) -> InlineKeyboardMarkup:
        """Действия с конкретной заметкой"""
        keyboard = [
            [
                InlineKeyboardButton("Изменить", callback_data=f"edit_{note_id}"),
                InlineKeyboardButton("Удалить", callback_data=f"delete_{note_id}")
            ],
            [
                InlineKeyboardButton("Напомнить", callback_data=f"remind_{note_id}"),
                InlineKeyboardButton("Отметить выполненным", callback_data=f"complete_{note_id}")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_reminder_options() -> InlineKeyboardMarkup:
        """Опции для напоминания"""
        keyboard = [
            [
                InlineKeyboardButton("Через 1 час", callback_data="remind_1h"),
                InlineKeyboardButton("Через 3 часа", callback_data="remind_3h")
            ],
            [
                InlineKeyboardButton("Завтра утром", callback_data="remind_tomorrow"),
                InlineKeyboardButton("Через неделю", callback_data="remind_week")
            ],
            [
                InlineKeyboardButton("Выбрать дату", callback_data="remind_custom"),
                InlineKeyboardButton("Без напоминания", callback_data="remind_none")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_quick_dates() -> InlineKeyboardMarkup:
        """Быстрый выбор даты"""
        keyboard = [
            [
                InlineKeyboardButton("Сегодня", callback_data="date_today"),
                InlineKeyboardButton("Завтра", callback_data="date_tomorrow")
            ],
            [
                InlineKeyboardButton("Через 3 дня", callback_data="date_3days"),
                InlineKeyboardButton("Через неделю", callback_data="date_week")
            ],
            [
                InlineKeyboardButton("Следующий месяц", callback_data="date_month"),
                InlineKeyboardButton("Своя дата", callback_data="date_custom")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_quick_times() -> InlineKeyboardMarkup:
        """Быстрый выбор времени"""
        keyboard = [
            [
                InlineKeyboardButton("08:00", callback_data="time_0800"),
                InlineKeyboardButton("09:00", callback_data="time_0900"),
                InlineKeyboardButton("10:00", callback_data="time_1000")
            ],
            [
                InlineKeyboardButton("12:00", callback_data="time_1200"),
                InlineKeyboardButton("14:00", callback_data="time_1400"),
                InlineKeyboardButton("16:00", callback_data="time_1600")
            ],
            [
                InlineKeyboardButton("18:00", callback_data="time_1800"),
                InlineKeyboardButton("20:00", callback_data="time_2000"),
                InlineKeyboardButton("22:00", callback_data="time_2200")
            ],
            [
                InlineKeyboardButton("Свое время", callback_data="time_custom")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_confirmation(action: str, note_id: int) -> InlineKeyboardMarkup:
        """Клавиатура подтверждения действия"""
        keyboard = [
            [
                InlineKeyboardButton("Да", callback_data=f"confirm_{action}_{note_id}"),
                InlineKeyboardButton("Нет", callback_data=f"cancel_{action}_{note_id}")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_notes_pagination(page: int, total_pages: int, notes_ids: List[int]) -> InlineKeyboardMarkup:
        """Пагинация для списка заметок"""
        keyboard = []

        # Кнопки навигации
        nav_buttons = []
        if page > 0:
            nav_buttons.append(InlineKeyboardButton("Предыдущая", callback_data=f"page_{page - 1}"))

        nav_buttons.append(InlineKeyboardButton(f"{page + 1}/{total_pages}", callback_data="current_page"))

        if page < total_pages - 1:
            nav_buttons.append(InlineKeyboardButton("Следующая", callback_data=f"page_{page + 1}"))

        if nav_buttons:
            keyboard.append(nav_buttons)

        # Кнопки выбора заметки (первые 5 на странице)
        start_idx = page * 5
        end_idx = min(start_idx + 5, len(notes_ids))

        for i in range(start_idx, end_idx):
            note_id = notes_ids[i]
            keyboard.append([InlineKeyboardButton(f"Заметка {note_id}", callback_data=f"select_{note_id}")])

        keyboard.append([InlineKeyboardButton("Закрыть", callback_data="close_list")])

        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_note_categories() -> InlineKeyboardMarkup:
        """Категории для заметок"""
        keyboard = [
            [
                InlineKeyboardButton("Работа", callback_data="cat_work"),
                InlineKeyboardButton("Личное", callback_data="cat_personal")
            ],
            [
                InlineKeyboardButton("Покупки", callback_data="cat_shopping"),
                InlineKeyboardButton("Здоровье", callback_data="cat_health")
            ],
            [
                InlineKeyboardButton("Учеба", callback_data="cat_study"),
                InlineKeyboardButton("Финансы", callback_data="cat_finance")
            ],
            [
                InlineKeyboardButton("Без категории", callback_data="cat_none"),
                InlineKeyboardButton("Своя категория", callback_data="cat_custom")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_priority_buttons() -> InlineKeyboardMarkup:
        """Кнопки приоритета"""
        keyboard = [
            [
                InlineKeyboardButton("Высокий", callback_data="priority_high"),
                InlineKeyboardButton("Средний", callback_data="priority_medium")
            ],
            [
                InlineKeyboardButton("Низкий", callback_data="priority_low"),
                InlineKeyboardButton("Без приоритета", callback_data="priority_none")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_sort_options() -> InlineKeyboardMarkup:
        """Опции сортировки заметок"""
        keyboard = [
            [
                InlineKeyboardButton("По дате создания", callback_data="sort_created"),
                InlineKeyboardButton("По дате напоминания", callback_data="sort_reminder")
            ],
            [
                InlineKeyboardButton("По приоритету", callback_data="sort_priority"),
                InlineKeyboardButton("По алфавиту", callback_data="sort_alphabet")
            ],
            [
                InlineKeyboardButton("Сначала старые", callback_data="sort_old"),
                InlineKeyboardButton("Сначала новые", callback_data="sort_new")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    @staticmethod
    def get_settings_menu() -> InlineKeyboardMarkup:
        """Меню настроек"""
        keyboard = [
            [
                InlineKeyboardButton("Часовой пояс", callback_data="setting_timezone"),
                InlineKeyboardButton("Язык", callback_data="setting_language")
            ],
            [
                InlineKeyboardButton("Уведомления", callback_data="setting_notifications"),
                InlineKeyboardButton("Формат даты", callback_data="setting_dateformat")
            ],
            [
                InlineKeyboardButton("Очистить историю", callback_data="setting_clear"),
                InlineKeyboardButton("Экспорт данных", callback_data="setting_export")
            ],
            [
                InlineKeyboardButton("Назад в меню", callback_data="back_to_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)


class TextMessages:
    """Текстовые сообщения для кнопок"""

    ADD_NOTE = "Добавить заметку"
    MY_NOTES = "Мои заметки"
    SEARCH_NOTES = "Поиск заметок"
    STATISTICS = "Статистика"
    HELP = "Помощь"
    BACK = "Назад"

    # Категории
    CATEGORY_WORK = "Работа"
    CATEGORY_PERSONAL = "Личное"
    CATEGORY_SHOPPING = "Покупки"
    CATEGORY_HEALTH = "Здоровье"
    CATEGORY_STUDY = "Учеба"
    CATEGORY_FINANCE = "Финансы"

    # Приоритеты
    PRIORITY_HIGH = "Высокий"
    PRIORITY_MEDIUM = "Средний"
    PRIORITY_LOW = "Низкий"

    # Действия
    EDIT = "Изменить"
    DELETE = "Удалить"
    SET_REMINDER = "Напомнить"
    MARK_DONE = "Отметить выполненным"

    # Напоминания
    REMINDER_1H = "Через 1 час"
    REMINDER_3H = "Через 3 часа"
    REMINDER_TOMORROW = "Завтра утром"
    REMINDER_WEEK = "Через неделю"
    REMINDER_CUSTOM = "Выбрать дату"
    REMINDER_NONE = "Без напоминания"

    # Даты
    DATE_TODAY = "Сегодня"
    DATE_TOMORROW = "Завтра"
    DATE_3DAYS = "Через 3 дня"
    DATE_WEEK = "Через неделю"
    DATE_MONTH = "Следующий месяц"
    DATE_CUSTOM = "Своя дата"

    # Подтверждение
    YES = "Да"
    NO = "Нет"
    CONFIRM = "Подтвердить"
    CANCEL = "Отмена"


def create_time_keyboard(current_hour: int = 9) -> InlineKeyboardMarkup:
    """Создает клавиатуру для выбора времени часов"""
    keyboard = []
    row = []

    for hour in range(0, 24):
        hour_str = str(hour).zfill(2)
        row.append(InlineKeyboardButton(f"{hour_str}:00", callback_data=f"hour_{hour_str}"))

        if len(row) == 4:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)

    # Кнопки для выбора минут
    keyboard.append([
        InlineKeyboardButton("15 мин", callback_data="min_15"),
        InlineKeyboardButton("30 мин", callback_data="min_30"),
        InlineKeyboardButton("45 мин", callback_data="min_45"),
        InlineKeyboardButton("00 мин", callback_data="min_00")
    ])

    keyboard.append([InlineKeyboardButton("Готово", callback_data="time_done")])

    return InlineKeyboardMarkup(keyboard)


def create_calendar_keyboard(year: int = None, month: int = None) -> InlineKeyboardMarkup:
    """Создает клавиатуру календаря"""
    if year is None or month is None:
        now = datetime.now()
        year = now.year
        month = now.month

    keyboard = []

    # Заголовок с месяцем и годом
    month_names = [
        "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
        "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
    ]
    header = f"{month_names[month - 1]} {year}"
    keyboard.append([InlineKeyboardButton(header, callback_data="calendar_header")])

    # Дни недели
    weekdays = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    keyboard.append([
        InlineKeyboardButton(day, callback_data=f"weekday_{day}")
        for day in weekdays
    ])

    # Дни месяца
    first_day = datetime(year, month, 1)
    last_day = datetime(year, month + 1, 1) - timedelta(days=1) if month < 12 else datetime(year + 1, 1, 1) - timedelta(
        days=1)

    # Определяем день недели для 1-го числа
    start_weekday = (first_day.weekday() + 1) % 7  # 0-6, где 0=Пн

    days = []
    # Пустые кнопки до первого дня
    for _ in range(start_weekday):
        days.append(InlineKeyboardButton(" ", callback_data="empty"))

    # Дни месяца
    for day in range(1, last_day.day + 1):
        days.append(InlineKeyboardButton(str(day), callback_data=f"day_{year}_{month}_{day}"))

    # Разбиваем на строки по 7 дней
    for i in range(0, len(days), 7):
        keyboard.append(days[i:i + 7])

    # Навигация
    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    next_month = month + 1 if month < 12 else 1
    next_year = year if month < 12 else year + 1

    keyboard.append([
        InlineKeyboardButton("<", callback_data=f"cal_{prev_year}_{prev_month}"),
        InlineKeyboardButton("Сегодня", callback_data="cal_today"),
        InlineKeyboardButton(">", callback_data=f"cal_{next_year}_{next_month}")
    ])

    return InlineKeyboardMarkup(keyboard)