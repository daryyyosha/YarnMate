import os
import colorsys
import re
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


# Доступные цветовые сочетания
def available_palette_schemes(hex_color):
    h, l, s = hex_to_hls(hex_color)

    # Для ахроматических цветов
    if s < 0.12:
        return [
            "Монохромное",
            "Тёплое",
            "Холодное",
            "Акцентное",
            "Нейтральное"
        ]

    # Для цветных оттенков
    return [
        "Монохромное",
        "Аналоговое",
        "Комплементарное",
        "Триада",
        "Нейтральное"
    ]


# (5) Создание цветовых сочетаний
def generate_colors(hex_color, scheme):
    h, l, s = hex_to_hls(hex_color)
    colors = []

    # Проверяем доступность выбранного сочетания
    if scheme not in available_palette_schemes(hex_color):
        raise ValueError(
            "Для этого цвета выбери другое сочетание"
        )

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

    # Тёплые оттенки
    elif scheme == "Тёплое":
        colors = ["#C28E9A", "#AD7B6C"]

    # Холодные оттенки
    elif scheme == "Холодное":
        colors = ["#8E9AC2", "#8EC2B6"]

    # Акцентные оттенки
    elif scheme == "Акцентное":
        colors = ["#F5F0E6", "#800020"]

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

        # Не заменяем серый оттенок цветным
        if s1 < 0.12 and s2 >= 0.12:
            continue

        # Сравниваем нейтральные оттенки в RGB
        if scheme == "Нейтральное" or s1 < 0.12:
            r1, g1, b1 = hex_to_rgb(target)
            r2, g2, b2 = hex_to_rgb(yarn["hex"])

            score = (
                (r1 - r2) ** 2
                + (g1 - g2) ** 2
                + (b1 - b2) ** 2
            ) ** 0.5

            if score > 55:
                continue

        else:
            # Расстояние между цветовыми тонами
            difference = hue_distance(h1, h2)

            # Проверяем цветовой тон
            if difference > 15 or s2 < 0.12:
                continue

            # Проверяем светлоту
            if abs(l1 - l2) > 0.12:
                continue

            # Проверяем насыщенность
            if abs(s1 - s2) > 0.20:
                continue

            # Оцениваем сходство цветов
            score = (
                difference
                + abs(l1 - l2) * 50
                + abs(s1 - s2) * 30
            )

        # Запоминаем наиболее подходящую пряжу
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
    # Белые и молочные оттенки
    "#FFFFFF": "Белый",
    "#FFFAFA": "Снежно-белый",
    "#FFFFF0": "Айвори",
    "#FFFDD0": "Сливочный",
    "#FAF0E6": "Льняной",
    "#F5F0E6": "Молочный",
    "#F0EAD6": "Яичная скорлупа",
    "#E5D5BC": "Кремовый",
    "#E8E4D9": "Жемчужный",
    "#EAE0C8": "Натуральный",

    # Серые и чёрные оттенки
    "#000000": "Чёрный",
    "#292929": "Угольный",
    "#36454F": "Антрацитовый",
    "#45434A": "Графитовый",
    "#505050": "Тёмно-серый",
    "#696969": "Дымчато-серый",
    "#808080": "Серый",
    "#929292": "Мышиный",
    "#A9A9A9": "Пепельный",
    "#C0C0C0": "Светло-серый",
    "#D3D3D3": "Серебристый",
    "#E0E0E0": "Очень светло-серый",
    "#8B8589": "Серо-лиловый",
    "#B8B8AA": "Тёплый серый",
    "#A8AFB7": "Холодный серый",

    # Бежевые оттенки
    "#D2B48C": "Бежевый",
    "#E6D5B8": "Светло-бежевый",
    "#C3B091": "Песочный",
    "#DCC7AA": "Овсяный",
    "#C19A6B": "Верблюжий",
    "#B49A83": "Капучино",
    "#B5A397": "Серо-бежевый",
    "#988C80": "Тауп",
    "#B8A99A": "Грейдж",
    "#CCB49A": "Латте",
    "#E3BC9A": "Телесный",
    "#D6C6AD": "Пшеничный",

    # Коричневые оттенки
    "#795044": "Коричневый",
    "#52352B": "Шоколадный",
    "#3E2923": "Тёмно-шоколадный",
    "#36251D": "Эспрессо",
    "#6F4E37": "Кофейный",
    "#A67B5B": "Кофе с молоком",
    "#967969": "Какао",
    "#AD7B6C": "Светло-коричневый",
    "#954535": "Каштановый",
    "#80461B": "Рыже-коричневый",
    "#A0522D": "Сиена",
    "#B87333": "Медный",
    "#AF6E4D": "Карамельный",
    "#8B6B4A": "Ореховый",
    "#654321": "Тёмно-коричневый",

    # Красные и бордовые оттенки
    "#FF0000": "Красный",
    "#FF2400": "Алый",
    "#DC143C": "Малиново-красный",
    "#E34234": "Киноварь",
    "#C41E3A": "Карминовый",
    "#B22222": "Кирпично-красный",
    "#8B0000": "Тёмно-красный",
    "#800020": "Бордовый",
    "#722F37": "Винный",
    "#800032": "Бургунди",
    "#6D1A36": "Тёмно-винный",
    "#9F5666": "Приглушённый бордовый",
    "#A64D57": "Приглушённый красный",
    "#A52A2A": "Красно-коричневый",
    "#B03060": "Малиновый",
    "#911E42": "Вишнёвый",
    "#632A38": "Тёмно-вишнёвый",

    # Розовые оттенки
    "#FFC0CB": "Розовый",
    "#FFB6C1": "Светло-розовый",
    "#FF69B4": "Ярко-розовый",
    "#FF1493": "Насыщенный розовый",
    "#FF00FF": "Фуксия",
    "#E75480": "Тёмно-розовый",
    "#C71585": "Малиново-розовый",
    "#C28E9A": "Пыльная роза",
    "#E2CACF": "Пудрово-розовый",
    "#E8B4B8": "Нежно-розовый",
    "#F4D6DB": "Балетно-розовый",
    "#D8A7B1": "Приглушённый розовый",
    "#B76E79": "Розовое золото",
    "#AB6B7D": "Тёмная пыльная роза",
    "#D291BC": "Розово-сиреневый",
    "#E6A8D7": "Орхидея",
    "#D46A92": "Ягодно-розовый",
    "#C28EB4": "Розово-лиловый",

    # Оранжевые и персиковые оттенки
    "#FFA500": "Оранжевый",
    "#FF8C00": "Тёмно-оранжевый",
    "#FF7518": "Тыквенный",
    "#F28500": "Мандариновый",
    "#CC5500": "Жжёный оранжевый",
    "#E2725B": "Терракотовый",
    "#C65D3B": "Тёмно-терракотовый",
    "#D88C70": "Приглушённый терракотовый",
    "#FF7F50": "Коралловый",
    "#F88379": "Светло-коралловый",
    "#FA8072": "Лососевый",
    "#FFDAB9": "Персиковый",
    "#FBCEB1": "Абрикосовый",
    "#F5B895": "Приглушённый персиковый",

    # Жёлтые оттенки
    "#FFFF00": "Жёлтый",
    "#FFF44F": "Лимонный",
    "#FFFACD": "Светло-лимонный",
    "#FFD700": "Золотистый",
    "#FFC30B": "Янтарный",
    "#D4A017": "Горчичный",
    "#C99700": "Тёмно-горчичный",
    "#CC7722": "Охра",
    "#DAA520": "Медово-золотистый",
    "#E4C76B": "Приглушённый жёлтый",
    "#F3E5AB": "Ванильный",
    "#F6E27F": "Соломенный",
    "#F8E8A6": "Пастельно-жёлтый",
    "#E9D66B": "Светло-горчичный",

    # Зелёные оттенки
    "#008000": "Зелёный",
    "#00FF00": "Ярко-зелёный",
    "#228B22": "Лесной зелёный",
    "#006400": "Тёмно-зелёный",
    "#046307": "Тёмно-изумрудный",
    "#009B77": "Изумрудный",
    "#2E8B57": "Насыщенный зелёный",
    "#447950": "Приглушённый зелёный",
    "#475F40": "Мшистый зелёный",
    "#355E3B": "Хвойный",
    "#254D32": "Бутылочно-зелёный",
    "#4F7942": "Папоротниковый",
    "#808000": "Оливковый",
    "#556B2F": "Тёмно-оливковый",
    "#8A9A5B": "Моховой",
    "#78866B": "Хаки",
    "#9AC28E": "Шалфейный",
    "#A3B18A": "Серо-зелёный",
    "#BBC9A8": "Светло-шалфейный",
    "#B2AC88": "Приглушённый оливковый",
    "#93C572": "Фисташковый",
    "#C7EA9C": "Светло-фисташковый",
    "#7CFC00": "Салатовый",
    "#BFFF00": "Лаймовый",
    "#98FB98": "Нежно-зелёный",
    "#8FBC8F": "Пастельно-зелёный",
    "#A8C3A0": "Эвкалиптовый",
    "#647C64": "Тёмный шалфей",

    # Мятные и бирюзовые оттенки
    "#8EC2B6": "Мятный",
    "#B8E0D2": "Светло-мятный",
    "#AAF0D1": "Пастельно-мятный",
    "#3EB489": "Насыщенный мятный",
    "#40E0D0": "Ярко-бирюзовый",
    "#008080": "Бирюзовый",
    "#00CED1": "Насыщенный бирюзовый",
    "#AFEEEE": "Светло-бирюзовый",
    "#5F9EA0": "Приглушённый бирюзовый",
    "#66CDAA": "Аквамариновый",
    "#7FFFD4": "Светлый аквамарин",
    "#446D79": "Морская волна",
    "#305C60": "Тёмная морская волна",
    "#4E8585": "Серо-бирюзовый",
    "#006D77": "Глубокий бирюзовый",
    "#008B8B": "Тёмно-бирюзовый",
    "#007F82": "Петрольный",
    "#28536B": "Тёмный петроль",
    "#4D8076": "Приглушённый сине-зелёный",
    "#80B5B0": "Пастельно-бирюзовый",

    # Голубые оттенки
    "#ADD8E6": "Голубой",
    "#87CEEB": "Небесно-голубой",
    "#87CEFA": "Светло-голубой",
    "#B0E0E6": "Пудрово-голубой",
    "#E0F7FA": "Ледяной голубой",
    "#89CFF0": "Нежно-голубой",
    "#6CA6CD": "Приглушённый голубой",
    "#8E9AC2": "Серо-голубой",
    "#A3B5C7": "Пыльно-голубой",
    "#7393B3": "Дымчато-голубой",
    "#4682B4": "Стальной голубой",
    "#6495ED": "Васильковый",
    "#9FB4CC": "Пастельно-голубой",

    # Синие оттенки
    "#0000FF": "Синий",
    "#0047AB": "Кобальтовый",
    "#4169E1": "Королевский синий",
    "#120A8F": "Ультрамариновый",
    "#1E90FF": "Ярко-синий",
    "#0F52BA": "Сапфировый",
    "#1560BD": "Джинсовый",
    "#4B6584": "Приглушённый синий",
    "#506D84": "Серо-синий",
    "#2F4F6F": "Глубокий синий",
    "#192841": "Тёмно-синий",
    "#000080": "Морской синий",
    "#191970": "Полуночно-синий",
    "#23395B": "Чернильный",
    "#3F51B5": "Сине-фиолетовый",

    # Фиолетовые, сиреневые и сливовые оттенки
    "#800080": "Пурпурный",
    "#8A2BE2": "Ярко-фиолетовый",
    "#6A0DAD": "Насыщенный фиолетовый",
    "#7B68EE": "Светло-фиолетовый",
    "#504479": "Приглушённый фиолетовый",
    "#58405F": "Тёмный фиолетовый",
    "#49405F": "Серо-фиолетовый",
    "#493D89": "Холодный фиолетовый",
    "#4B0082": "Индиго",
    "#9370DB": "Аметистовый",
    "#A48FBF": "Приглушённый сиреневый",
    "#C8A2C8": "Сиреневый",
    "#D8BFD8": "Светло-сиреневый",
    "#B57EDC": "Лавандовый",
    "#B5A4D0": "Пыльная лаванда",
    "#E6E6FA": "Светло-лавандовый",
    "#C5A3C9": "Лиловый",
    "#9B7BA8": "Приглушённый лиловый",
    "#9966CC": "Аметистово-фиолетовый",
    "#70405F": "Сливовый",
    "#5F4056": "Тёмно-сливовый",
    "#8E4585": "Насыщенный сливовый",
    "#602F54": "Баклажановый",
    "#614051": "Приглушённый баклажановый",
    "#452839": "Тёмно-баклажановый",
    "#9F679C": "Приглушённый пурпурный",
    "#C9A0DC": "Пастельно-лиловый",
}


# (9) Оттенки для выбора цвета при добавлении пряжи
# Первые 27 номеров сохранены; остальные дополняют палитру.
COLOR_REFERENCE_ORDER = [
    "#FFFFFF",  # 1
    "#E5D5BC",  # 2
    "#D2B48C",  # 3
    "#808080",  # 4
    "#45434A",  # 5
    "#795044",  # 6
    "#52352B",  # 7
    "#C28E9A",  # 8
    "#E2CACF",  # 9
    "#FFC0CB",  # 10
    "#9F5666",  # 11
    "#800020",  # 12
    "#E2725B",  # 13
    "#FF7F50",  # 14
    "#D4A017",  # 15
    "#808000",  # 16
    "#9AC28E",  # 17
    "#8EC2B6",  # 18
    "#008080",  # 19
    "#446D79",  # 20
    "#ADD8E6",  # 21
    "#8E9AC2",  # 22
    "#192841",  # 23
    "#C8A2C8",  # 24
    "#B57EDC",  # 25
    "#70405F",  # 26
    "#800080",  # 27
    "#000000",  # 28
    "#292929",  # 29
    "#505050",  # 30
    "#696969",  # 31
    "#C0C0C0",  # 32
    "#E0E0E0",  # 33
    "#FFFFF0",  # 34
    "#F5F0E6",  # 35
    "#C3B091",  # 36
    "#B5A397",  # 37
    "#3E2923",  # 38
    "#AD7B6C",  # 39
    "#A67B5B",  # 40
    "#FF0000",  # 41
    "#8B0000",  # 42
    "#722F37",  # 43
    "#FF69B4",  # 44
    "#FF00FF",  # 45
    "#D8A7B1",  # 46
    "#FFA500",  # 47
    "#FFDAB9",  # 48
    "#FFFF00",  # 49
    "#F3E5AB",  # 50
    "#008000",  # 51
    "#447950",  # 52
    "#475F40",  # 53
    "#009B77",  # 54
    "#93C572",  # 55
    "#40E0D0",  # 56
    "#0000FF",  # 57
    "#4B6584",  # 58
    "#504479",  # 59
    "#58405F",  # 60
]

# Один и тот же список используется для картинки и обработки ответа
COLOR_REFERENCE = [
    (hex_color, color_names[hex_color])
    for hex_color in COLOR_REFERENCE_ORDER
]


# Загрузка шрифта с поддержкой русских букв
def _load_font(size=20):
    possible_fonts = [
        "/System/Library/Fonts/Supplemental/Arial.ttf",  # macOS
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",  # Linux
        "C:/Windows/Fonts/arial.ttf",  # Windows
        "DejaVuSans.ttf",
        "arial.ttf",
    ]

    for font_path in possible_fonts:
        try:
            return ImageFont.truetype(font_path, size)
        except OSError:
            continue

    return ImageFont.load_default(size=size)


# (10) Создание картинки со всеми доступными для выбора оттенками
def generate_color_reference_image(output_path=None):
    if output_path is None:
        output_path = os.path.join(
            os.path.dirname(__file__), "images", "color_reference.png"
        )

    # Создаём папку, если её ещё нет
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    columns = 5
    card_width = 240
    card_height = 140
    padding = 12
    top_padding = 16

    rows = (len(COLOR_REFERENCE) + columns - 1) // columns
    width = padding + columns * (card_width + padding)
    height = top_padding + rows * (card_height + padding)

    image = Image.new("RGB", (width, height), "#F5F1EB")
    draw = ImageDraw.Draw(image)

    number_font = _load_font(30)
    hex_font = _load_font(20)
    name_font = _load_font(20)

    for i, (hex_color, color_name) in enumerate(COLOR_REFERENCE):
        row = i // columns
        col = i % columns

        x = padding + col * (card_width + padding)
        y = top_padding + row * (card_height + padding)

        # Цветовая карточка
        draw.rounded_rectangle(
            (x, y, x + card_width, y + card_height),
            radius=12, fill="#FFFFFF"
        )
        draw.rounded_rectangle(
            (x + 5, y + 5, x + card_width - 5, y + 85),
            radius=8, fill=hex_color, outline="#D8D2C8"
        )

        # Номер на светлом фоне: его видно на любом цвете
        draw.rounded_rectangle(
            (x + 12, y + 12, x + 72, y + 53),
            radius=6, fill="#FFFFFF"
        )
        draw.text(
            (x + 42, y + 32), str(i + 1),
            fill="#222222", font=number_font, anchor="mm"
        )

        # HEX-код в нижней части карточки
        draw.text(
            (x + 10, y + 92), hex_color,
            fill="#333333", font=hex_font
        )

        # Название оттенка: уменьшаем шрифт, если оно длинное
        font = name_font
        size = 20
        while draw.textlength(color_name, font=font) > card_width - 20 and size > 10:
            size -= 1
            font = _load_font(size)

        draw.text(
            (x + 10, y + 115), color_name,
            fill="#333333", font=font
        )

    image.save(output_path, format="PNG")
    image.close()
    return str(output_path)


# (11) Текстовая расшифровка номеров (если нужна)
def get_color_reference_text():
    lines = ["Доступные оттенки:\n"]

    for i, (hex_color, color_name) in enumerate(COLOR_REFERENCE, start=1):
        lines.append(f"{i}. {color_name} — {hex_color}")

    return "\n".join(lines)


# (12) Преобразование номера или HEX-кода в HEX-код
def resolve_color_choice(user_input):
    if not isinstance(user_input, str):
        raise ValueError("Введи номер оттенка или HEX-код")

    text = user_input.strip().upper()

    # Если пользователь выбрал номер с картинки
    if text.isascii() and text.isdecimal():
        index = int(text)

        if 1 <= index <= len(COLOR_REFERENCE):
            return COLOR_REFERENCE[index - 1][0]

        raise ValueError("Неверный номер оттенка")

    # Если пользователь ввёл HEX-код вручную
    if re.fullmatch(r"#[0-9A-F]{6}", text) is None:
        raise ValueError("Неверный HEX-код")

    return text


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
