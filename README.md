# Telegram Notes Bot

> Telegram-бот для заметок и напоминаний: команды, интерактивные клавиатуры и хранение данных в SQLite.

**Стек:** Python · python-telegram-bot 20.7 · SQLite · python-dotenv

## Возможности

Бот хранит заметки пользователя в SQLite, показывает их через команды и клавиатуры, позволяет удалять заметки и задавать время напоминания.

**Команды:** `/start`, `/add`, `/list`, `/delete`, `/help`, `/menu`.

## Запуск

```bash
git clone https://github.com/shvlade/Bot_tg.git
cd Bot_tg
python -m venv .venv
```

Активируйте `.venv` (`.venv\Scripts\Activate.ps1` в PowerShell или `source .venv/bin/activate` в bash), затем:

```bash
python -m pip install -r requirements.txt
python -m pip install "python-telegram-bot[job-queue]==20.7"
```

Скопируйте `.env.example` в `.env`, задайте **свой** `BOT_TOKEN` из BotFather и запустите:

```bash
python bot.py
```

Extra `job-queue` нужен для периодической отправки напоминаний: код проверяет наличие очереди заданий. Для работы нужен доступ к Telegram API.

## Структура

| Файл | Назначение |
| --- | --- |
| `bot.py` | Точка входа и обработчики |
| `database.py` | Хранение и выборка заметок |
| `keyboards.py` | Клавиатуры, календарь и тексты интерфейса |
| `config.py` | Чтение переменных окружения |
| `.env.example` | Безопасный пример настройки без токена |

## Настройка секретов

`.env` предназначен для локальной машины и исключён из новых коммитов. Ранее опубликованный токен нужно отозвать и перевыпустить через BotFather: удаление файла из текущей версии не очищает историю Git.

Учебный проект; внешнее соединение с Telegram и доставку напоминаний нужно проверить со своим токеном.

---

[← Профиль и другие проекты](https://github.com/shvlade) · [Каталог проектов](https://github.com/shvlade/shvlade/blob/main/PROJECTS.md)
