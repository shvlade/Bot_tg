from telegram import ReplyKeyboardMarkup, KeyboardButton

# Главное меню
main_menu = ReplyKeyboardMarkup([
    [KeyboardButton("Помощь"), KeyboardButton("Настройки")],
    [KeyboardButton("Информация")]
], resize_keyboard=True)

# Клавиатура с контактом
contact_keyboard = ReplyKeyboardMarkup([
    [KeyboardButton("Отправить контакт", request_contact=True)]
], resize_keyboard=True)