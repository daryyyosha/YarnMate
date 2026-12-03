from storage import get_user, save_user


# Добавление пряжи в коллекцию
def add_yarn(
    user_id, name, color, hex_color, weight, length, material, skeins, needles, hook
):
    user = get_user(user_id)

    # Сохраняем характеристики пряжи в словарь
    yarn = {
        "name": name,
        "color": color,
        "hex": hex_color,
        "weight": weight,
        "length": length,
        "material": material,
        "skeins": skeins,
        "needles": needles,
        "hook": hook,
    }

    user["yarns"].append(yarn)
    save_user(user_id, user)


# Получение списка пряжи пользователя
def get_yarns(user_id):
    user = get_user(user_id)

    return user["yarns"]


# Удаление пряжи из коллекции
def delete_yarn(user_id, number):
    user = get_user(user_id)

    if 1 <= number <= len(user["yarns"]):
        user["yarns"].pop(number - 1)
        save_user(user_id, user)
        return True

    return False


# Подсчёт общего веса пряжи
def total_weight(yarns):
    weight = 0

    for yarn in yarns:
        weight += yarn["weight"]

    return weight


# Подсчёт общего количества моточков
def total_skeins(yarns):
    count = 0

    for yarn in yarns:
        count += yarn.get("skeins", 0)

    return count


# Подсчёт метража пряжи
def total_length(yarn):
    return yarn["weight"] * yarn["length"] / 100


# Редактирование количества и веса пряжи
def update_yarn(user_id, index, weight, skeins):
    user = get_user(user_id)
    yarns = user["yarns"]

    # Проверяем существование выбранной пряжи
    if 0 <= index < len(yarns):
        yarns[index]["weight"] = weight
        yarns[index]["skeins"] = skeins

        # Сохраняем изменения
        save_user(user_id, user)

        return True

    return False
