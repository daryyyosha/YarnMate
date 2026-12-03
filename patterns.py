import json
import os
from yarn import total_length

# Путь к каталогу изделий
file_path = os.path.join(os.path.dirname(__file__), "data", "patterns.json")


# Чтение каталога изделий
def load_patterns():
    with open(file_path, "r", encoding="utf-8") as file:
        patterns = json.load(file)

    return patterns


# Группировка пряжи по схожей толщине
def group_yarns(yarns, tolerance=0.2):
    groups = []

    for yarn in yarns:
        group = []

        for other_yarn in yarns:
            length1 = yarn["length"]
            length2 = other_yarn["length"]

            # Разница метража относительно меньшего значения
            difference = abs(length1 - length2) / min(length1, length2)

            if difference <= tolerance and length2 >= length1:
                group.append(other_yarn)

        # Не добавляем одинаковые группы
        if group not in groups:
            groups.append(group)

    return groups


# Подсчёт общего метража группы
def group_length(group):
    meters = 0

    for yarn in group:
        meters += total_length(yarn)

    return meters


# Расчёт эквивалентного метража двух нитей
def double_length(length1, length2):
    length = length1 * length2 / (length1 + length2)

    return length


# Подбор вариантов вязания в одну нить
def single_strand(yarns, pattern):
    suitable = []
    variants = []

    # Проверяем толщину каждой пряжи
    for yarn in yarns:
        if pattern["min_length"] <= yarn["length"] <= pattern["max_length"]:
            suitable.append(yarn)

    groups = group_yarns(suitable)

    for group in groups:
        variants.append(
            {"yarns": group, "available": group_length(group), "strands": 1}
        )

    return variants


# Подбор вариантов вязания в две нити
def double_strand(yarns, pattern):
    variants = []

    # Перебираем возможные пары пряжи
    for i in range(len(yarns)):
        for j in range(i, len(yarns)):
            yarn1 = yarns[i]
            yarn2 = yarns[j]

            # Рассчитываем метраж объединённой нити
            length = double_length(yarn1["length"], yarn2["length"])

            # Проверяем, подходит ли итоговая толщина
            if pattern["min_length"] <= length <= pattern["max_length"]:

                # Если складываем одну пряжу вдвое
                if i == j:
                    available = total_length(yarn1) / 2
                    group = [yarn1]

                # Если соединяем две разные пряжи
                else:
                    available = min(total_length(yarn1), total_length(yarn2))
                    group = [yarn1, yarn2]

                variants.append(
                    {
                        "yarns": group,
                        "available": available,
                        "strands": 2,
                        "combined_length": length,
                    }
                )

    return variants


# Подбор подходящих изделий
def find_patterns(yarns, technique, level, strands=1):
    patterns = load_patterns()
    results = []

    for pattern in patterns:

        # Проверяем технику и уровень сложности
        if pattern["technique"] != technique:
            continue

        if level != "любой" and pattern["level"] != level:
            continue

        # Выбираем способ вязания
        if strands == 1:
            variants = single_strand(yarns, pattern)
        else:
            variants = double_strand(yarns, pattern)

        best_result = None

        for variant in variants:
            available = variant["available"]
            required = pattern["meters"]

            # Подсчитываем остаток и недостающий метраж
            variant["pattern"] = pattern
            variant["missing"] = max(0, required - available)
            variant["remaining"] = max(0, available - required)

            # Выбираем наиболее подходящий вариант
            if best_result is None:
                best_result = variant

            elif variant["missing"] < best_result["missing"]:
                best_result = variant

            elif variant["missing"] == best_result["missing"]:
                if variant["remaining"] < best_result["remaining"]:
                    best_result = variant

        if best_result is not None:
            results.append(best_result)

    # Сортируем изделия по необходимому метражу
    # и количеству недостающей пряжи
    results.sort(key=lambda result: (result["missing"], -result["pattern"]["meters"]))

    return results[:3]
