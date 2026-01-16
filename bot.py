import telebot
from telebot import types
import json
import os

TOKEN = "8509265379:AAFSAieIiXDBHczgXzqiGvp6ZklPFejqJs0"
ADMIN_ID = 1527882990   # ← ВСТАВЬ СВОЙ ID

bot = telebot.TeleBot(TOKEN)

PRODUCTS_FILE = "products.json"


# === ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ===

def load_products():
    if not os.path.exists(PRODUCTS_FILE):
        return []
    with open(PRODUCTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_products(products):
    with open(PRODUCTS_FILE, "w", encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=4)


# === СТАРТ ===
@bot.message_handler(commands=["start"])
def start(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)

    btn1 = types.KeyboardButton("📦 Каталог")
    btn2 = types.KeyboardButton("🛒 Корзина")
    btn3 = types.KeyboardButton("🛠 Админ-панель")
    btn4 = types.KeyboardButton("📞 Контакты")

    markup.add(btn1, btn2, btn3, btn4)

    bot.send_message(message.chat.id, "Выберите действие:", reply_markup=markup)


# === АДМИН-ПАНЕЛЬ ===
@bot.message_handler(func=lambda m: m.text == "🛠 Админ-панель")
def admin_panel(message):
    if message.from_user.id != ADMIN_ID:
        bot.send_message(message.chat.id, "⛔ У вас нет доступа.")
        return

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(
        types.KeyboardButton("➕ Добавить товар"),
        types.KeyboardButton("➖ Удалить товар"),
        types.KeyboardButton("📋 Список товаров"),
	types.KeyboardButton("✏ Изменить цену"),
        types.KeyboardButton("⬅ Назад")
    )

    bot.send_message(message.chat.id, "Админ-панель:", reply_markup=markup)


# === ДОБАВЛЕНИЕ ТОВАРА — ШАГ 1 ===
@bot.message_handler(func=lambda m: m.text == "➕ Добавить товар")
def ask_name(message):
    if message.from_user.id != ADMIN_ID:
        return

    bot.send_message(message.chat.id, "Введите название товара:")
    bot.register_next_step_handler(message, ask_price)


def ask_price(message):
    name = message.text
    bot.send_message(message.chat.id, "Введите цену товара:")
    bot.register_next_step_handler(message, ask_photo, name)


def ask_photo(message, name):
    price = int(message.text)

    bot.send_message(message.chat.id, "Отправьте фото товара:")
    bot.register_next_step_handler(message, save_product, name, price)


def save_product(message, name, price):
    if not message.photo:
        bot.send_message(message.chat.id, "❌ Ошибка: нужно отправить фото.")
        return

    file_id = message.photo[-1].file_id
    file = bot.get_file(file_id)

    photo_path = f"photos/{name}.jpg"

    downloaded = bot.download_file(file.file_path)
    with open(photo_path, "wb") as f:
        f.write(downloaded)

    products = load_products()
    products.append({"name": name, "price": price, "photo": photo_path})
    save_products(products)

    bot.send_message(message.chat.id, "✔ Товар успешно добавлен!")


# === ПОСМОТРЕТЬ ТОВАРЫ ===
@bot.message_handler(func=lambda m: m.text == "📋 Список товаров")
def list_products(message):
    if message.from_user.id != ADMIN_ID:
        return

    products = load_products()
    if not products:
        bot.send_message(message.chat.id, "Каталог пуст.")
        return

    text = "📋 Список товаров:\n\n"
    for p in products:
        text += f"• {p['name']} — {p['price']} сомони\n"

    bot.send_message(message.chat.id, text)


# === УДАЛЕНИЕ ТОВАРА ===
@bot.message_handler(func=lambda m: m.text == "➖ Удалить товар")
def delete_step(message):
    if message.from_user.id != ADMIN_ID:
        return

    products = load_products()
    markup = types.InlineKeyboardMarkup()

    for p in products:
        markup.add(
            types.InlineKeyboardButton(
                text=p["name"],
                callback_data=f"del_{p['name']}"
            )
        )

    bot.send_message(message.chat.id, "Выберите товар для удаления:", reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data.startswith("del_"))
def delete_product(call):
    name = call.data.replace("del_", "")
    products = load_products()

    products = [p for p in products if p["name"] != name]
    save_products(products)

    bot.answer_callback_query(call.id, "Удалено!")
    bot.send_message(call.message.chat.id, f"Товар «{name}» удалён.")

# === ИЗМЕНЕНИЕ ЦЕНЫ ТОВАРА ===
@bot.message_handler(func=lambda m: m.text == "✏ Изменить цену")
def choose_product_for_price(message):
    if message.from_user.id != ADMIN_ID:
        return

    products = load_products()
    if not products:
        bot.send_message(message.chat.id, "Каталог пуст.")
        return

    markup = types.InlineKeyboardMarkup()

    for p in products:
        markup.add(
            types.InlineKeyboardButton(
                text=p['name'],
                callback_data=f"editprice_{p['name']}"
            )
        )

    bot.send_message(message.chat.id, "Выберите товар:", reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data.startswith("editprice_"))
def enter_new_price(call):
    name = call.data.replace("editprice_", "")
    bot.send_message(call.message.chat.id, f"Введите новую цену для товара «{name}»:")
    bot.register_next_step_handler(call.message, save_new_price, name)


def save_new_price(message, name):
    try:
        new_price = int(message.text)
    except:
        bot.send_message(message.chat.id, "Ошибка: нужно ввести число.")
        return

    products = load_products()

    for p in products:
        if p["name"] == name:
            p["price"] = new_price

    save_products(products)

    bot.send_message(message.chat.id, f"Цена для «{name}» обновлена.")

# === КОНТАКТЫ ===
@bot.message_handler(func=lambda m: m.text == "📞 Контакты")
def contacts(message):
    bot.send_message(
        message.chat.id,
        "📞 +992 112 10 10 12\n📍 Душанбе\nInstagram: @muslihiddini_f"
    )


bot.polling(none_stop=True)
