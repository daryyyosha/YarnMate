import os
import re
from urllib.parse import quote

# Словарь названий изделий и их синонимов
synonyms = {
    "свитер": ["свитер", "джемпер", "пуловер", "sweater", "jumper", "pullover"],
    "кардиган": ["кардиган", "cardigan"],
    "жилет": ["жилет", "vest", "waistcoat"],
    "балаклава": ["балаклав", "balaclava"],
    "шапка": ["шапк", "бини", "hat", "beanie"],
    "чепчик": ["чепчик", "bonnet"],
    "капор": ["капор", "hood", "hooded"],
    "косынка": ["косынк", "bandana", "bandanna", "kerchief", "headscarf", "headscarves"],
    "шарф": ["шарф", "scarf", "scarves"],
    "снуд": ["снуд", "cowl", "neckwarmer"],
    "носки": ["носк", "носок", "sock"],
    "митенки": ["митен", "fingerless", "mitts"],
    "варежки": ["вареж", "mittens"],
    "сумка": ["сумк", "авоськ", "шопер", "bag", "tote"],
    "квадрат": ["квадрат", "бабушкин", "square", "granny"],
    "топ": ["топ", "майк", "top", "tank"],
    "игрушка": ["игруш", "амигуруми", "toy", "amigurumi"],
    "повязка": ["повязк", "headband", "hairband"],
    "косметичка": ["косметич", "pouch"],
    "подставка": ["подставк", "coaster"],
}


# (1) Загрузка мастер-классов из плейлистов
def load_tutorials():
    tutorials = []
    used_urls = []

    for filename in ["playlist1.txt", "playlist2.txt"]:
        file_path = os.path.join(os.path.dirname(__file__), "data", filename)

        if not os.path.exists(file_path):
            continue

        with open(file_path, "r", encoding="utf-8") as file:
            for line in file:

                if " | " not in line:
                    continue

                title, url = line.strip().rsplit(" | ", 1)

                # Пропускаем видео без названия
                if title == "NA" or not title:
                    continue

                # Пропускаем повторяющиеся ссылки
                if url in used_urls:
                    continue

                tutorials.append({"title": title, "url": url})

                used_urls.append(url)

    return tutorials


# (2) Подготовка текста для поиска
def prepare_text(text):
    text = text.lower().replace("ё", "е")

    # Извлекаем слова без знаков пунктуации
    words = re.findall(r"[a-zа-я0-9]+", text)

    return words


# (3) Проверка совпадений с синонимами
def match_words(words, variants):
    for word in words:
        for variant in variants:

            if word == variant:
                return True

            # Учитываем окончания русских слов
            if not variant.isascii():
                if word.startswith(variant):
                    return True

            # Учитываем множественное число в английском
            elif word == variant + "s":
                return True

    return False


# (4) Определение техники вязания
def get_techniques(words):
    crochet = match_words(words, ["крюч", "гачк", "crochet", "crocheted", "crocheting"])

    needles = match_words(words, ["спиц", "needle", "needles"])

    if crochet and needles:
        return ["спицы", "крючок"]

    if crochet:
        return ["крючок"]

    if needles or match_words(words, ["knit", "knitted", "knitting"]):
        return ["спицы"]

    return []


# (5) Поиск подходящих мастер-классов
def find_tutorials(query):
    tutorials = load_tutorials()
    results = []

    words = prepare_text(query)
    techniques = get_techniques(words)

    # Определяем, какие изделия ищет пользователь
    categories = []

    for category, variants in synonyms.items():
        if match_words(words, variants):
            categories.append(category)

    # Слова, которые не учитываем при оценке совпадений
    stop_words = [
        "вязание",
        "вязания",
        "вязать",
        "связать",
        "мастер",
        "класс",
        "мк",
        "для",
        "из",
        "на",
        "и",
        "как",
        "спицами",
        "спицы",
        "крючком",
        "крючок",
        "knitting",
        "crochet",
        "tutorial",
    ]

    keywords = []

    for word in words:
        if word not in stop_words:
            keywords.append(word)

    # Перебираем мастер-классы
    for tutorial in tutorials:
        title_words = prepare_text(tutorial["title"])
        title_techniques = get_techniques(title_words)

        # Пропускаем явно неподходящую технику вязания
        if techniques and title_techniques:
            compatible = False

            for technique in techniques:
                if technique in title_techniques:
                    compatible = True

            if not compatible:
                continue

        # Проверяем совпадение категорий изделий
        if categories:
            matched = 0

            for category in categories:
                if match_words(title_words, synonyms[category]):
                    matched += 1

            if matched != len(categories):
                continue

        # Если категория неизвестна, ищем по словам
        else:
            if not keywords:
                continue

            if not all(word in title_words for word in keywords):
                continue

        # Оцениваем соответствие мастер-класса запросу
        score = 0

        for word in keywords:
            if word in title_words:
                score += 2

        # Дополнительные баллы за совпадение техники
        for technique in techniques:
            if technique in title_techniques:
                score += 3

        # Дополнительный балл за обучающее видео
        if match_words(title_words, ["tutorial", "мастер", "мк", "masterclass"]):
            score += 1

        results.append(
            {"title": tutorial["title"], "url": tutorial["url"], "score": score}
        )

    # Сортируем по степени соответствия запросу
    results.sort(key=lambda tutorial: tutorial["score"], reverse=True)

    return results[:5]


# (6) Создание поисковых ссылок
def search_links(query):
    query = quote(query)

    links = {
        "YouTube": "https://www.youtube.com/results?search_query=" + query,
        "VK Видео": "https://vkvideo.ru/?q=" + query,
        "Rutube": "https://rutube.ru/search/?query=" + query,
    }

    return links
