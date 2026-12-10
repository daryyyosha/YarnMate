import os
import re
import math
import telebot
from telebot import types
from dotenv import load_dotenv
from yarn import add_yarn, get_yarns, delete_yarn
from yarn import update_yarn
from yarn import total_weight, total_length, total_skeins
from patterns import find_patterns
from colors import make_palette, palette_image, get_color_name
from colors import generate_color_reference_image, resolve_color_choice
from colors import hex_to_hls
from colors import available_palette_schemes
from tutorials import find_tutorials, search_links
from saved import add_saved, get_saved, delete_saved
from saved import pattern_shopping
from uuid import uuid4

# Загружаем токен бота
load_dotenv()
token = os.getenv("BOT_TOKEN")

if not token:
    raise ValueError("Укажи BOT_TOKEN в файле .env")

bot = telebot.TeleBot(token, threaded=False)

# Главное меню бота
@bot.message_handler(commands=["start"])
def start(message):
    menu = types.ReplyKeyboardMarkup(resize_keyboard=True)

    menu.row("🧶 Мои запасы пряжи", "🤍 Избранное")
    menu.row("🧥 Что связать из запасов?")
    menu.row("🎨 Подобрать цветовую палитру")
    menu.row("🔍 Найти мастер-класс", "🛒 Список покупок")

    bot.send_message(
        message.chat.id,
        "Привет! Я YarnMate 🧶\n\n"
        "Помогу превратить твои запасы пряжи в новое изделие, "
        "подобрать цвета и найти мастер-класс.\n\n"
        "Чем займёмся сегодня?",
        reply_markup=menu,
    )

# Меню запасов пряжи
@bot.message_handler(func=lambda message: message.text == "🧶 Мои запасы пряжи")
def yarn_menu(message):
    menu = types.ReplyKeyboardMarkup(resize_keyboard=True)

    menu.row("➕ Добавить пряжу")
    menu.row("📋 Посмотреть запасы")
    menu.row("✏️ Редактировать пряжу", "➖ Удалить пряжу")
    menu.row("⬅️ Главное меню")

    bot.send_message(message.chat.id, "Твоя коллекция пряжи 🧶", reply_markup=menu)


# Вопросы для пошагового добавления пряжи
yarn_questions = [
    ("name", "Введи название пряжи."),
    ("color", "Введи название цвета."),
    ("hex", "Выбери оттенок, наиболее близкий к цвету твоей пряжи.\n\n"
        "Введи номер цвета с картинки (от 1 до 60).\n"
        "Если знаешь точный HEX-код, можешь ввести его вручную.\n"
        "Например: #C28E9A"),
    ("skeins", "Сколько моточков у тебя есть?"),
    ("skein_weight", "Какой вес одного моточка в граммах?"),
    ("length", "Какой метраж пряжи на 100 г?\nНапример: 200"),
    ("material", "Какой состав пряжи?\nНапример: 100% шерсть"),
    ("needles", "Рекомендуемый размер спиц?\nНапример: 3-4 мм. Если не знаешь, введи -"),
    ("hook", "Рекомендуемый размер крючка?\nНапример: 3.5-4.5 мм. Если не знаешь, введи -"),
]

# (1) Начало добавления новой пряжи
@bot.message_handler(
    func=lambda message: message.text == "➕ Добавить пряжу"
)
def yarn_add(message):

    # Создаём словарь для характеристик пряжи
    yarn_data = {}

    bot.send_message(
        message.chat.id,
        "Добавим новую пряжу в твою коллекцию 🧶\n\n"
        "Ответь на несколько вопросов.\n"
        "Для отмены введи /cancel",
        reply_markup=types.ReplyKeyboardRemove()
    )

    yarn_question(message, yarn_data, 0)

# (2) Вывод очередного вопроса
def yarn_question(message, yarn_data, step):

    field, question = yarn_questions[step]

    # На шаге выбора цвета отправляем картинку с оттенками
    if field == "hex":
        image_path = generate_color_reference_image()

        with open(image_path, "rb") as image:
            bot.send_photo(message.chat.id, image)

    msg = bot.send_message(
        message.chat.id,
        f"Шаг {step + 1}/{len(yarn_questions)}\n\n"
        f"{question}"
    )

    bot.register_next_step_handler(
        msg, yarn_answer, yarn_data, step
    )

# (3) Обработка ответа пользователя
def yarn_answer(message, yarn_data, step):

    # Проверяем отмену добавления
    if message.text == "/cancel":
        yarn_menu(message)
        return

    if message.text == "/start":
        start(message)
        return

    value = (message.text or "").strip()
    field = yarn_questions[step][0]

    try:

        # Проверяем, что ответ не пустой
        if not value:
            raise ValueError

        # Получаем HEX-код по номеру оттенка или введённому коду
        if field == "hex":
            value = resolve_color_choice(value)

        # Проверяем количество моточков
        elif field == "skeins":
            value = int(value)

            if value <= 0:
                raise ValueError

        # Проверяем вес и метраж
        elif field in ["skein_weight", "length"]:
            value = float(value.replace(",", "."))

            if value <= 0 or not math.isfinite(value):
                raise ValueError

    except ValueError:
        bot.send_message(
            message.chat.id,
            "Некорректное значение. Попробуй ещё раз."
        )

        yarn_question(message, yarn_data, step)
        return

    # Сохраняем характеристику в словарь
    yarn_data[field] = value

    # Показываем выбранный оттенок пряжи
    if field == "hex":
        palette = [{"hex": value}]

        image = palette_image(palette)

        bot.send_photo(
            message.chat.id,
            image,
            caption=f"Выбранный оттенок: {get_color_name(value)}"
        )

        image.close()

    # Переходим к следующему вопросу
    step += 1

    if step < len(yarn_questions):
        yarn_question(message, yarn_data, step)

    else:
        yarn_save(message, yarn_data)

# (4) Сохранение пряжи в коллекцию
def yarn_save(message, yarn_data):

    # Рассчитываем общий вес пряжи
    weight = yarn_data["skeins"] * yarn_data["skein_weight"]

    # Рассчитываем общий метраж
    meters = weight * yarn_data["length"] / 100

    # Добавляем пряжу в коллекцию
    add_yarn(
        message.from_user.id,
        yarn_data["name"],
        yarn_data["color"],
        yarn_data["hex"],
        weight,
        yarn_data["length"],
        yarn_data["material"],
        yarn_data["skeins"],
        yarn_data["needles"],
        yarn_data["hook"]
    )

    # Выводим информацию о добавленной пряже
    text = (
        "✅ Пряжа успешно добавлена!\n\n"
        f"Название: {yarn_data['name']}\n"
        f"Цвет: {yarn_data['color']}\n"
        f"HEX: {yarn_data['hex']}\n"
        f"Количество моточков: {yarn_data['skeins']}\n"
        f"Вес одного моточка: {yarn_data['skein_weight']:g} г\n"
        f"Общий вес: {weight:g} г\n"
        f"Метраж: {yarn_data['length']:g} м / 100 г\n"
        f"Общий метраж: {meters:g} м\n"
        f"Состав: {yarn_data['material']}\n"
        f"Спицы: {yarn_data['needles']}\n"
        f"Крючок: {yarn_data['hook']}"
    )

    bot.send_message(message.chat.id, text)

    yarn_menu(message)

# Просмотр коллекции пряжи
@bot.message_handler(func=lambda message: message.text == "📋 Посмотреть запасы")
def yarn_show(message):
    yarns = get_yarns(message.from_user.id)

    # Проверяем, есть ли пряжа в коллекции
    if len(yarns) == 0:
        bot.send_message(message.chat.id, "Твоя коллекция пока пуста")
        return

    text = "🧶 Твои запасы пряжи:\n\n"

    # Перебираем всю пряжу в коллекции
    for i in range(len(yarns)):
        yarn = yarns[i]

        text += (
            f"{i + 1}. {yarn['name']}\n"
            f"Цвет: {yarn['color']}\n"
            f"HEX: {yarn['hex']}\n"
            f"Количество моточков: {yarn.get('skeins', 'не указано')}\n"
            f"Вес: {yarn['weight']:g} г\n"
            f"Метраж: {yarn['length']:g} м / 100 г\n"
            f"Общий метраж: {total_length(yarn):g} м\n"
            f"Состав: {yarn['material']}\n"
            f"Спицы: {yarn.get('needles', 'не указано')}\n"
            f"Крючок: {yarn.get('hook', 'не указано')}\n\n"
        )

    # Подсчитываем общие запасы
    text += (
        f"Всего моточков: {total_skeins(yarns)}\n"
        f"Общий вес пряжи: {total_weight(yarns):g} г"
    )

    bot.send_message(message.chat.id, text)

# Удаление пряжи из коллекции
@bot.message_handler(func=lambda message: message.text == "➖ Удалить пряжу")
def yarn_remove(message):
    yarns = get_yarns(message.from_user.id)

    # Проверяем, есть ли что удалять
    if len(yarns) == 0:
        bot.send_message(message.chat.id, "Твоя коллекция пока пуста")
        return

    yarn_show(message)

    msg = bot.send_message(
        message.chat.id,
        "Введи номер пряжи, которую хочешь удалить.\n" "Для отмены введи /cancel",
        reply_markup=types.ReplyKeyboardRemove(),
    )

    bot.register_next_step_handler(msg, yarn_remove_number)

# Обработка номера удаляемой пряжи
def yarn_remove_number(message):
    if message.text == "/start":
        start(message)
        return

    if message.text == "/cancel":
        yarn_menu(message)
        return

    try:
        number = int(message.text)

        if delete_yarn(message.from_user.id, number):
            bot.send_message(message.chat.id, "Пряжа удалена")
        else:
            bot.send_message(message.chat.id, "Такого номера нет")

    except (ValueError, TypeError):
        bot.send_message(message.chat.id, "Нужно ввести число")

    yarn_menu(message)

# Возвращение в главное меню
@bot.message_handler(func=lambda message: message.text == "⬅️ Главное меню")
def back_to_menu(message):
    start(message)

# Подбор изделий из запасов пряжи
@bot.message_handler(func=lambda message: message.text == "🧥 Что связать из запасов?")
def pattern_menu(message):
    yarns = get_yarns(message.from_user.id)

    # Проверяем наличие пряжи в коллекции
    if len(yarns) == 0:
        bot.send_message(message.chat.id, "Сначала добавь пряжу в свою коллекцию 🧶")
        return

    menu = types.ReplyKeyboardMarkup(resize_keyboard=True)
    menu.row("Спицы", "Крючок")
    menu.row("/cancel")

    msg = bot.send_message(
        message.chat.id, "Какой техникой хочешь вязать?", reply_markup=menu
    )

    bot.register_next_step_handler(msg, pattern_technique)

# Выбор техники вязания
def pattern_technique(message):
    if message.text in ["/cancel", "/start"]:
        start(message)
        return

    technique = (message.text or "").lower()

    # Проверяем выбранную технику
    if technique not in ["спицы", "крючок"]:
        pattern_menu(message)
        return

    menu = types.ReplyKeyboardMarkup(resize_keyboard=True)
    menu.row("Начальный", "Средний")
    menu.row("Продвинутый", "Любой")
    menu.row("/cancel")

    msg = bot.send_message(
        message.chat.id, "Выбери уровень сложности изделия:", reply_markup=menu
    )

    bot.register_next_step_handler(msg, pattern_level, technique)

# Выбор уровня сложности
def pattern_level(message, technique):
    if message.text in ["/cancel", "/start"]:
        start(message)
        return

    level = (message.text or "").lower()

    # Проверяем выбранный уровень
    if level not in ["начальный", "средний", "продвинутый", "любой"]:
        msg = bot.send_message(message.chat.id, "Выбери уровень сложности из меню")

        bot.register_next_step_handler(msg, pattern_level, technique)
        return

    # Выбор количества нитей
    menu = types.ReplyKeyboardMarkup(resize_keyboard=True)
    menu.row("🧵 В одну нить")
    menu.row("🧶 В две нити")
    menu.row("✨ Все варианты")
    menu.row("/cancel")

    msg = bot.send_message(
        message.chat.id, "Как хочешь использовать свою пряжу?", reply_markup=menu
    )

    bot.register_next_step_handler(msg, pattern_show, technique, level)

# Вывод подходящих изделий
def pattern_show(message, technique, level):
    if message.text in ["/cancel", "/start"]:
        start(message)
        return

    # Определяем количество нитей
    if message.text == "🧵 В одну нить":
        modes = [1]

    elif message.text == "🧶 В две нити":
        modes = [2]

    elif message.text == "✨ Все варианты":
        modes = [1, 2]

    else:
        msg = bot.send_message(message.chat.id, "Выбери количество нитей из меню")

        bot.register_next_step_handler(msg, pattern_show, technique, level)
        return

    yarns = get_yarns(message.from_user.id)

    # Перебираем выбранные способы вязания
    for strands in modes:
        results = find_patterns(yarns, technique, level, strands)

        if strands == 1:
            bot.send_message(message.chat.id, "🧵 Варианты вязания в одну нить")
        else:
            bot.send_message(message.chat.id, "🧶 Варианты вязания в две нити")

        # Проверяем наличие подходящих изделий
        if len(results) == 0:
            bot.send_message(message.chat.id, "Подходящих изделий не найдено")
            continue

        # Перебираем найденные изделия
        for i in range(len(results)):
            result = results[i]
            pattern = result["pattern"]

            text = (
                f"{i + 1}. {pattern['name']}\n\n"
                f"Техника: {pattern['technique']}\n"
                f"Сложность: {pattern['level']}\n"
                f"Количество нитей: {strands}\n"
                f"Примерный расход: {pattern['meters']} м\n"
                f"Доступно рабочей нити: {result['available']:g} м\n\n"
                "Подходящая пряжа:\n"
            )

            # Выводим характеристики подходящей пряжи
            materials = []

            for yarn in result["yarns"]:
                text += (
                    f"• {yarn['name']} — {yarn['color']}\n"
                    f"  Состав: {yarn['material']}\n"
                    f"  Метраж: {yarn['length']:g} м / 100 г\n"
                    f"  В наличии: {total_length(yarn):g} м\n"
                )

                if yarn["material"].lower() not in materials:
                    materials.append(yarn["material"].lower())

            # Дополнительная информация для двух нитей
            if strands == 2:
                text += (
                    f"\nИтоговый метраж двух нитей: "
                    f"{result['combined_length']:.1f} м / 100 г\n"
                )

                if len(result["yarns"]) == 1:
                    text += "Используем одну пряжу в два сложения.\n"
                else:
                    text += "Соединяем две разные нити.\n"

            # Проверяем, достаточно ли пряжи
            if result["missing"] == 0:
                text += (
                    "\n✅ По оценке пряжи достаточно!\n"
                    f"Остаток рабочей нити: {result['remaining']:g} м\n"
                )

            else:
                text += f"\n🛒 Не хватает рабочей нити: " f"{result['missing']:g} м\n"

                # Рассчитываем недостаток каждой нити
                if strands == 2:
                    required = pattern["meters"]

                    if len(result["yarns"]) == 1:
                        yarn = result["yarns"][0]
                        missing = max(0, required * 2 - total_length(yarn))

                        text += f"Докупить {yarn['color']}: " f"{missing:g} м\n"

                    else:
                        for yarn in result["yarns"]:
                            missing = max(0, required - total_length(yarn))

                            if missing > 0:
                                text += f"Докупить {yarn['color']}: " f"{missing:g} м\n"

            # Предупреждение при сочетании разных составов
            if len(materials) > 1:
                text += (
                    "\n⚠️ Пряжа имеет разный состав. "
                    "Проверь, как материалы ведут себя после ВТО.\n"
                )

            text += "\nРекомендую связать образец " "и проверить плотность вязания."

            # Создаём кнопки поиска мастер-классов
            menu = tutorial_keyboard(pattern["search"], include_catalog=True)

            # Сохраняем информацию об изделии
            item = {"text": text, "query": pattern["search"]}

            # Добавляем кнопку избранного
            menu.add(saved_button(message.from_user.id, "favorites", item))

            # Если пряжи не хватает, добавляем кнопку покупок
            if result["missing"] > 0:
                shopping_item = {"text": pattern_shopping(result)}

                menu.add(saved_button(message.from_user.id, "shopping", shopping_item))

            # Отправляем изделие
            bot.send_message(message.chat.id, text, reply_markup=menu)

    start(message)

# Подбор цветовой палитры
@bot.message_handler(
    func=lambda message: message.text == "🎨 Подобрать цветовую палитру"
)
def palette_menu(message):
    yarns = get_yarns(message.from_user.id)

    # Проверяем наличие пряжи
    if len(yarns) == 0:
        bot.send_message(message.chat.id, "Сначала добавь пряжу в свою коллекцию 🧶")
        return

    text = "Выбери основной цвет из своих запасов:\n\n"

    for i in range(len(yarns)):
        yarn = yarns[i]

        text += f"{i + 1}. {yarn['name']} — " f"{yarn['color']}\n"

    text += "\nВведи номер пряжи.\n" "Для отмены введи /cancel"

    msg = bot.send_message(
        message.chat.id, text, reply_markup=types.ReplyKeyboardRemove()
    )

    bot.register_next_step_handler(msg, palette_choose_color)

# Выбор основного цвета
def palette_choose_color(message):
    if message.text in ["/cancel", "/start"]:
        start(message)
        return

    yarns = get_yarns(message.from_user.id)

    try:
        number = int(message.text)

        if not 1 <= number <= len(yarns):
            raise ValueError

    except (ValueError, TypeError):
        msg = bot.send_message(
            message.chat.id,
            "Введи правильный номер пряжи"
        )

        bot.register_next_step_handler(msg, palette_choose_color)
        return

    base_yarn = yarns[number - 1]

    # Меню цветовых сочетаний
    menu = types.ReplyKeyboardMarkup(resize_keyboard=True)

    # Получаем доступные сочетания для основного цвета
    schemes = available_palette_schemes(base_yarn["hex"])

    # Располагаем кнопки по две в строке
    for i in range(0, len(schemes), 2):
        menu.row(*schemes[i:i + 2])

    menu.row("/cancel")

    # Отправляем сообщение с кнопками
    msg = bot.send_message(
        message.chat.id,
        f"Основной цвет: {base_yarn['color']}\n\n"
        "Какое цветовое сочетание хочешь подобрать?",
        reply_markup=menu,
    )

    bot.register_next_step_handler(msg, palette_show, base_yarn)

# Создание и вывод цветовой палитры
def palette_show(message, base_yarn):
    if message.text in ["/cancel", "/start"]:
        start(message)
        return

    scheme = message.text

    schemes = available_palette_schemes(base_yarn["hex"])

    # Проверяем выбранный тип сочетания
    if scheme not in schemes:
        msg = bot.send_message(message.chat.id, "Выбери тип сочетания из меню")

        bot.register_next_step_handler(msg, palette_show, base_yarn)
        return

    yarns = get_yarns(message.from_user.id)

    # Создаём палитру
    try:
        palette = make_palette(base_yarn, yarns, scheme)

    except ValueError as error:
        bot.send_message(message.chat.id, str(error))
        palette_menu(message)
        return

    # Создаём и отправляем изображение
    image = palette_image(palette)

    bot.send_photo(message.chat.id, image)

    image.close()

    if scheme == "Триада":
        text = "🎨 Триадное сочетание\n\n"
    else:
        text = f"🎨 {scheme} сочетание\n\n"

    # Выводим информацию о каждом цвете
    for i in range(len(palette)):
        item = palette[i]
        yarn = item["yarn"]

        # Определяем название оттенка
        color = item["hex"]
        name = get_color_name(color)

        if yarn is not None:
            text += (
                f"{i + 1}. {name} ({color})\n"
                f"✅ Есть в запасах\n"
                f"{yarn['name']} — {yarn['color']}\n"
                f"Количество: {yarn['weight']:g} г\n\n"
            )

        else:
            text += (
                f"{i + 1}. {name} ({color})\n"
                "🛒 Подходящего цвета нет в запасах\n"
                "Можно докупить похожий оттенок\n\n"
            )

    text += (
        "Названия оттенков приблизительные. "
        "Перед покупкой проверяй реальные цвета пряжи."
    )

    # Создаём меню для сохранения палитры
    menu = types.InlineKeyboardMarkup()

    colors = []
    missing_colors = []

    for item in palette:
        colors.append(item["hex"])

        # Запоминаем отсутствующие оттенки
        if item["yarn"] is None:
            missing_colors.append(item["hex"])

    # Сохраняем информацию о палитре
    favorite = {"text": text, "colors": colors}

    menu.add(saved_button(message.from_user.id, "favorites", favorite))

    # Если нужных цветов нет в запасах
    if len(missing_colors) > 0:
        shopping_text = "Необходимые оттенки пряжи:\n"

        for color in missing_colors:
            shopping_text += f"• {color}\n"

        shopping_item = {"text": shopping_text}

        menu.add(saved_button(message.from_user.id, "shopping", shopping_item))

    bot.send_message(message.chat.id, text, reply_markup=menu)

    start(message)

# Создание кнопок для поиска мастер-классов
def tutorial_keyboard(query, include_catalog=False):
    links = search_links(query)
    menu = types.InlineKeyboardMarkup()

    # Добавляем два наиболее подходящих МК из каталога
    if include_catalog:
        tutorials = find_tutorials(query)

        for i in range(len(tutorials[:2])):
            tutorial = tutorials[i]

            menu.add(
                types.InlineKeyboardButton(
                    f"▶️ МК {i + 1}: {tutorial['title'][:45]}", url=tutorial["url"]
                )
            )

    # Добавляем поиск на видеоплатформах
    for platform, url in links.items():
        menu.add(types.InlineKeyboardButton(platform, url=url))

    return menu

# Меню поиска мастер-классов
@bot.message_handler(func=lambda message: message.text == "🔍 Найти мастер-класс")
def tutorial_menu(message):
    msg = bot.send_message(
        message.chat.id,
        "Что хочешь связать? 🧶\n\n"
        "Введи название изделия и технику вязания.\n\n"
        "Например:\n"
        "• Свитер спицами\n"
        "• Сумка крючком\n"
        "• Балаклава спицами\n\n"
        "Для отмены введи /cancel",
        reply_markup=types.ReplyKeyboardRemove(),
    )

    bot.register_next_step_handler(msg, tutorial_show)

# Поиск и вывод мастер-классов
def tutorial_show(message):
    if message.text in ["/cancel", "/start"]:
        start(message)
        return

    query = (message.text or "").strip()

    # Проверяем наличие поискового запроса
    if not query:
        tutorial_menu(message)
        return

    results = find_tutorials(query)

    # Выводим МК из личного каталога
    if len(results) > 0:
        bot.send_message(message.chat.id, "📚 Мастер-классы из каталога:")

        for tutorial in results:
            menu = types.InlineKeyboardMarkup()

            menu.add(
                types.InlineKeyboardButton(
                    "▶️ Смотреть мастер-класс", url=tutorial["url"]
                )
            )

            # Сохраняем название и ссылку на мастер-класс
            item = {"text": tutorial["title"], "url": tutorial["url"]}

            # Добавляем кнопку избранного
            menu.add(saved_button(message.from_user.id, "favorites", item))

            bot.send_message(message.chat.id, tutorial["title"], reply_markup=menu)

    else:
        bot.send_message(message.chat.id, "В личном каталоге совпадений не найдено.")

    # Дополнительный поиск на видеоплатформах
    bot.send_message(
        message.chat.id,
        "🔍 Найти другие мастер-классы:",
        reply_markup=tutorial_keyboard(query + " вязание мастер класс"),
    )

    start(message)

# Храним действия, связанные с кнопками
saved_actions = {}

# Создание кнопок для сохранения и удаления
def saved_button(user_id, section, item, action="add"):

    # Создаём уникальный идентификатор кнопки
    button_id = uuid4().hex

    saved_actions[button_id] = {
        "user_id": user_id,
        "section": section,
        "item": item,
        "action": action,
    }

    if action == "delete":
        label = "➖ Удалить"

    elif section == "favorites":
        label = "🤍 В избранное"

    else:
        label = "🛒 В список покупок"

    return types.InlineKeyboardButton(label, callback_data="saved:" + button_id)

# Обработка нажатия кнопок
@bot.callback_query_handler(func=lambda call: (call.data or "").startswith("saved:"))
def saved_callback(call):
    button_id = call.data.split(":")[1]

    # Проверяем наличие действия
    if button_id not in saved_actions:
        bot.answer_callback_query(call.id, "Кнопка устарела. Открой раздел заново.")
        return

    data = saved_actions[button_id]
    user_id = call.from_user.id

    # Проверяем, кому принадлежит кнопка
    if user_id != data["user_id"]:
        bot.answer_callback_query(call.id, "Это кнопка другого пользователя")
        return

    section = data["section"]
    item = data["item"]

    # Удаление записи
    if data["action"] == "delete":
        if delete_saved(user_id, section, item):
            answer = "Запись удалена"
        else:
            answer = "Запись уже удалена"

    # Добавление записи
    else:
        if add_saved(user_id, section, item):

            if section == "favorites":
                answer = "Добавлено в избранное 🤍"
            else:
                answer = "Добавлено в список покупок 🛒"

        else:
            answer = "Такая запись уже сохранена"

    bot.answer_callback_query(call.id, answer, show_alert=True)

# Просмотр сохранённых записей
def show_saved(message, section):
    user_id = message.from_user.id
    items = get_saved(user_id, section)

    if len(items) == 0:
        bot.send_message(
            message.chat.id,
            "Здесь пока ничего нет"
        )
        return

    if section == "favorites":
        title = "🤍 Твоё избранное"
    else:
        title = "🛒 Твой список покупок"

    bot.send_message(message.chat.id, title)

    # Перебираем сохранённые записи
    for i in range(len(items)):
        item = items[i]
        menu = types.InlineKeyboardMarkup()
        text = item["text"]

        # Убираем старый номер изделия, чтобы не было двойной нумерации
        if "query" in item:
            text = re.sub(r"^\d+\.\s+", "", text, count=1)

        # Если сохранён мастер-класс
        if "url" in item:
            menu.add(
                types.InlineKeyboardButton(
                    "▶️ Смотреть мастер-класс",
                    url=item["url"]
                )
            )

        # Если сохранено изделие
        if "query" in item:
            menu = tutorial_keyboard(
                item["query"], include_catalog=True
            )

        # Получаем сохранённые цвета
        colors = item.get("colors", [])

        # Извлекаем HEX-коды из списка покупок
        if section == "shopping" and len(colors) == 0:
            colors = list(dict.fromkeys(re.findall(r"#[0-9A-Fa-f]{6}\b", text)))

        # Создаём изображение оттенков
        if len(colors) > 0:
            palette = []

            for color in colors:
                palette.append({"hex": color})

            image = palette_image(palette)

            bot.send_photo(message.chat.id, image)

            image.close()

        # Добавляем названия оттенков в список покупок
        if section == "shopping":
            for color in colors:
                name = get_color_name(color)

                text = text.replace(
                    color,
                    f"{name} ({color})"
                )

        # Добавляем кнопку удаления
        menu.add(
            saved_button(
                user_id, section, item, "delete"
            )
        )

        bot.send_message(
            message.chat.id,
            f"{i + 1}. {text}",
            reply_markup=menu
        )

# Просмотр избранного
@bot.message_handler(func=lambda message: message.text == "🤍 Избранное")
def favorites_menu(message):
    show_saved(message, "favorites")

# Просмотр списка покупок
@bot.message_handler(func=lambda message: message.text == "🛒 Список покупок")
def shopping_menu(message):
    show_saved(message, "shopping")


# (1) Выбор пряжи для редактирования
@bot.message_handler(
    func=lambda message: message.text == "✏️ Редактировать пряжу"
)
def yarn_edit(message):
    yarns = get_yarns(message.from_user.id)

    if len(yarns) == 0:
        bot.send_message(
            message.chat.id,
            "В твоей коллекции пока нет пряжи."
        )
        return

    text = "Выбери пряжу для редактирования:\n\n"

    # Выводим список запасов
    for i in range(len(yarns)):
        yarn = yarns[i]

        text += (
            f"{i + 1}. {yarn['name']} — {yarn['color']}\n"
            f"Вес: {yarn['weight']:g} г\n"
            f"Моточков: {yarn['skeins']}\n\n"
        )

    text += (
        "Введи номер пряжи.\n"
        "Для отмены введи /cancel"
    )

    msg = bot.send_message(
        message.chat.id,
        text,
        reply_markup=types.ReplyKeyboardRemove()
    )

    bot.register_next_step_handler(msg, yarn_edit_choose)

# (2) Получение номера пряжи
def yarn_edit_choose(message):
    if message.text == "/cancel":
        yarn_menu(message)
        return

    if message.text == "/start":
        start(message)
        return

    yarns = get_yarns(message.from_user.id)

    try:
        index = int(message.text) - 1

        # Проверяем корректность номера
        if not 0 <= index < len(yarns):
            raise ValueError

    except (ValueError, TypeError):
        msg = bot.send_message(
            message.chat.id,
            "Неверный номер. Попробуй ещё раз."
        )

        bot.register_next_step_handler(
            msg, yarn_edit_choose
        )
        return

    yarn = yarns[index]

    msg = bot.send_message(
        message.chat.id,
        f"Выбрана пряжа: {yarn['name']} — {yarn['color']}\n\n"
        f"Текущий вес: {yarn['weight']:g} г\n"
        f"Количество моточков: {yarn['skeins']}\n\n"
        "Введи новый общий вес пряжи в граммах."
    )

    bot.register_next_step_handler(
        msg, yarn_edit_weight, index
    )

# (3) Получение нового веса
def yarn_edit_weight(message, index):
    if message.text == "/cancel":
        yarn_menu(message)
        return

    if message.text == "/start":
        start(message)
        return

    try:
        weight = float((message.text or "").replace(",", "."))

        if weight <= 0 or not math.isfinite(weight):
            raise ValueError

    except ValueError:
        msg = bot.send_message(
            message.chat.id,
            "Введи положительное число."
        )

        bot.register_next_step_handler(
            msg, yarn_edit_weight, index
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "Введи новое количество моточков."
    )

    bot.register_next_step_handler(
        msg, yarn_edit_save, index, weight
    )

# (4) Сохранение изменений
def yarn_edit_save(message, index, weight):
    if message.text == "/cancel":
        yarn_menu(message)
        return

    if message.text == "/start":
        start(message)
        return

    try:
        skeins = int(message.text)

        if skeins <= 0:
            raise ValueError

    except (ValueError, TypeError):
        msg = bot.send_message(
            message.chat.id,
            "Введи целое положительное число."
        )

        bot.register_next_step_handler(
            msg, yarn_edit_save, index, weight
        )
        return

    # Обновляем характеристики пряжи
    if update_yarn(
        message.from_user.id, index, weight, skeins
    ):
        yarns = get_yarns(message.from_user.id)
        yarn = yarns[index]

        bot.send_message(
            message.chat.id,
            "✅ Запасы успешно обновлены!\n\n"
            f"{yarn['name']} — {yarn['color']}\n"
            f"Количество моточков: {skeins}\n"
            f"Общий вес: {weight:g} г\n"
            f"Общий метраж: {total_length(yarn):g} м"
        )

    else:
        bot.send_message(
            message.chat.id,
            "Не удалось обновить пряжу."
        )

    yarn_menu(message)

# Запуск бота
if __name__ == "__main__":
    print("YarnMate запущен!")
    bot.infinity_polling()
