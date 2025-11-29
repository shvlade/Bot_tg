# Только текст
text_handler = MessageHandler(filters.TEXT, text_handler_function)

# Только фото
photo_handler = MessageHandler(filters.PHOTO, photo_handler_function)

# Только документы
document_handler = MessageHandler(filters.DOCUMENT, document_handler_function)

# Комбинации фильтров
text_and_photo = MessageHandler(
    filters.TEXT | filters.PHOTO,
    combined_handler
)