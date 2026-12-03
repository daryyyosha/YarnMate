import colorsys
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO


# (1) Преобразование HEX-кода в RGB
def hex_to_rgb(hex_color):
    hex_color = hex_color.strip().lstrip("#")

    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)

    return r, g, b


# (2) Преобразование HEX-кода в HLS
def hex_to_hls(hex_color):
    r, g, b = hex_to_rgb(hex_color)

    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)

    return h * 360, l, s


# (3) Обратное преобразование HLS в HEX
def hls_to_hex(h, l, s):
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, l, s)

    return "#{:02X}{:02X}{:02X}".format(round(r * 255), round(g * 255), round(b * 255))


# (4) Расстояние между цветами на цветовом круге
def hue_distance(h1, h2):
    difference = abs(h1 - h2)

    return min(difference, 360 - difference)


# (5) Создание цветовых сочетаний
def generate_colors(hex_color, scheme):
    h, l, s = hex_to_hls(hex_color)
    colors = []

    # Для серых оттенков цветовой тон не определён
    if s < 0.12 and scheme in ["Аналоговое", "Комплементарное", "Триада"]:
        raise ValueError("Для этого сочетания выбери цветной оттенок")

    # Монохромное сочетание
    if scheme == "Монохромное":
        if l < 0.2:
            lightness = [l + 0.25, l + 0.5]
        elif l > 0.8:
            lightness = [l - 0.25, l - 0.5]
        else:
            lightness = [l - 0.18, l + 0.18]

        for value in lightness:
            colors.append(hls_to_hex(h, value, s))

    # Соседние цвета
    elif scheme == "Аналоговое":
        colors.append(hls_to_hex(h - 30, l, s))
        colors.append(hls_to_hex(h + 30, l, s))

    # Противоположный цвет
    elif scheme == "Комплементарное":
        colors.append(hls_to_hex(h + 180, l, s))

    # Три цвета на равном расстоянии
    elif scheme == "Триада":
        colors.append(hls_to_hex(h + 120, l, s))
        colors.append(hls_to_hex(h + 240, l, s))

    # Нейтральные оттенки
    elif scheme == "Нейтральное":
        colors = ["#E8E2D9", "#45434A"]

    return colors


# (6) Поиск подходящего цвета среди запасов
def find_matching_yarn(target, yarns, used, scheme):
    h1, l1, s1 = hex_to_hls(target)

    best_yarn = None
    best_score = float("inf")

    for yarn in yarns:

        # Не используем один цвет несколько раз
        if yarn["hex"].upper() in used:
            continue

        h2, l2, s2 = hex_to_hls(yarn["hex"])

        # Для нейтральных цветов сравниваем RGB
        if scheme == "Нейтральное" or s1 < 0.12:
            r1, g1, b1 = hex_to_rgb(target)
            r2, g2, b2 = hex_to_rgb(yarn["hex"])

            score = ((r1 - r2) ** 2 + (g1 - g2) ** 2 + (b1 - b2) ** 2) ** 0.5

            if score > 80:
                continue

        else:
            # Сравниваем оттенки на цветовом круге
            difference = hue_distance(h1, h2)

            if difference > 25 or s2 < 0.12:
                continue

            # Для монохромной палитры учитываем светлоту
            if scheme == "Монохромное":
                if abs(l1 - l2) > 0.15:
                    continue

            # Оцениваем сходство цветов
            score = difference + abs(l1 - l2) * 30 + abs(s1 - s2) * 10

        # Чем меньше значение, тем ближе цвет
        if score < best_score:
            best_score = score
            best_yarn = yarn

    return best_yarn


# (7) Создание палитры с учётом запасов пряжи
def make_palette(base_yarn, yarns, scheme):
    palette = []
    used = [base_yarn["hex"].upper()]

    # Добавляем основной цвет
    palette.append({"hex": base_yarn["hex"], "yarn": base_yarn})

    # Рассчитываем дополнительные цвета
    colors = generate_colors(base_yarn["hex"], scheme)

    for color in colors:
        if color.upper() in used:
            continue

        yarn = find_matching_yarn(color, yarns, used, scheme)

        # Если подходящая пряжа есть в запасах
        if yarn is not None:
            palette.append({"hex": yarn["hex"], "yarn": yarn})

            used.append(yarn["hex"].upper())

        # Если подходящего цвета нет
        else:
            palette.append({"hex": color, "yarn": None})

            used.append(color.upper())

    return palette


# (8) Создание изображения цветовой палитры
def palette_image(palette):
    width = 900
    height = 340

    image = Image.new("RGB", (width, height), "#F5F1EB")
    draw = ImageDraw.Draw(image)

    font = ImageFont.load_default(size=24)

    # Ширина одного цветового блока
    block = width // len(palette)

    for i in range(len(palette)):
        color = palette[i]["hex"]

        x1 = i * block
        x2 = (i + 1) * block

        # Рисуем цветовой блок
        draw.rectangle((x1 + 8, 8, x2 - 8, 270), fill=color)

        # Подписываем HEX-код
        draw.text((x1 + 20, 290), color, fill="#333333", font=font)

    # Сохраняем изображение в оперативной памяти
    result = BytesIO()
    image.save(result, format="PNG")
    image.close()
    result.seek(0)
    result.name = "palette.png"

    return result



# Словарь названий цветов
color_names = {
    "#FFFFFF": "Белый",
    "#FFFFF0": "Айвори",
    "#E5D5BC": "Кремовый",
    "#D2B48C": "Бежевый",
    "#000000": "Чёрный",
    "#45434A": "Графитовый",
    "#808080": "Серый",
    "#C0C0C0": "Светло-серый",
    "#795044": "Коричневый",
    "#52352B": "Шоколадный",
    "#C28E9A": "Пыльная роза",
    "#E2CACF": "Пудрово-розовый",
    "#FFC0CB": "Розовый",
    "#FF69B4": "Ярко-розовый",
    "#9F5666": "Приглушённый бордовый",
    "#800020": "Бордовый",
    "#FF0000": "Красный",
    "#E2725B": "Терракотовый",
    "#FF7F50": "Коралловый",
    "#FFA500": "Оранжевый",
    "#FFD700": "Золотистый",
    "#FFFF00": "Жёлтый",
    "#D4A017": "Горчичный",
    "#808000": "Оливковый",
    "#9AC28E": "Шалфейный",
    "#8EC2B6": "Мятный",
    "#008000": "Зелёный",
    "#046307": "Изумрудный",
    "#008080": "Бирюзовый",
    "#ADD8E6": "Голубой",
    "#8E9AC2": "Серо-голубой",
    "#0000FF": "Синий",
    "#192841": "Тёмно-синий",
    "#C8A2C8": "Сиреневый",
    "#C28EB4": "Розово-лиловый",
    "#B57EDC": "Лавандовый",
    "#800080": "Фиолетовый",
    "#58405F": "Сливовый"
}


# Определение названия цвета по HEX-коду
def get_color_name(hex_color):
    r1, g1, b1 = hex_to_rgb(hex_color)

    best_name = None
    best_distance = float("inf")

    # Перебираем цвета из словаря
    for color, name in color_names.items():
        r2, g2, b2 = hex_to_rgb(color)

        # Вычисляем расстояние между цветами
        distance = (
            (r1 - r2) ** 2
            + (g1 - g2) ** 2
            + (b1 - b2) ** 2
        ) ** 0.5

        # Запоминаем наиболее похожий цвет
        if distance < best_distance:
            best_distance = distance
            best_name = name

    return best_name
