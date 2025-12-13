# database.py
import sqlite3
import logging
from datetime import datetime
from typing import List, Optional, Tuple

logger = logging.getLogger(__name__)


class NotesDB:
    """Класс для работы с базой данных заметок"""

    def __init__(self, db_path: str = "notes.db"):
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """Создаем таблицу заметок"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Убираем DEFAULT CURRENT_TIMESTAMP - будем заполнять вручную
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                created_at TEXT NOT NULL,
                notify_at TEXT
            )
        ''')

        conn.commit()
        conn.close()
        logger.info("База данных инициализирована")

    def _get_connection(self):
        """Получаем соединение с базой"""
        return sqlite3.connect(self.db_path)

    def add_note(self, user_id: int, text: str, notify_at: Optional[str] = None) -> int:
        """Добавляем заметку с текущей датой"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Создаем timestamp вручную
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        try:
            cursor.execute(
                'INSERT INTO notes (user_id, text, created_at, notify_at) VALUES (?, ?, ?, ?)',
                (user_id, text, created_at, notify_at)
            )

            note_id = cursor.lastrowid
            conn.commit()
            logger.info(f"Заметка #{note_id} добавлена")
            return note_id

        except Exception as e:
            conn.rollback()
            logger.error(f"Ошибка при добавлении заметки: {e}")
            raise
        finally:
            conn.close()

    def get_notes(self, user_id: int) -> List[Tuple[int, str, Optional[str]]]:
        """Получаем заметки пользователя"""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                'SELECT id, text, notify_at FROM notes WHERE user_id = ? ORDER BY id DESC',
                (user_id,)
            )

            notes = []
            for row in cursor.fetchall():
                notes.append((row[0], row[1], row[2]))

            return notes

        finally:
            conn.close()

    def delete_note(self, note_id: int, user_id: int) -> bool:
        """Удаляем заметку"""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                'DELETE FROM notes WHERE id = ? AND user_id = ?',
                (note_id, user_id)
            )

            deleted = cursor.rowcount > 0
            conn.commit()
            return deleted

        except Exception as e:
            conn.rollback()
            logger.error(f"Ошибка при удалении: {e}")
            return False
        finally:
            conn.close()

    def get_due_reminders(self) -> List[Tuple[int, int, str]]:
        """Получаем заметки для напоминания"""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute(
                '''SELECT id, user_id, text FROM notes 
                   WHERE notify_at IS NOT NULL 
                   AND notify_at <= ?''',
                (current_time,)
            )

            reminders = []
            for row in cursor.fetchall():
                reminders.append((row[0], row[1], row[2]))

            return reminders

        finally:
            conn.close()

    def remove_reminder(self, note_id: int):
        """Убираем напоминание"""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                'UPDATE notes SET notify_at = NULL WHERE id = ?',
                (note_id,)
            )

            conn.commit()
            logger.info(f"Напоминание #{note_id} удалено")

        except Exception as e:
            conn.rollback()
            logger.error(f"Ошибка при удалении напоминания: {e}")
        finally:
            conn.close()