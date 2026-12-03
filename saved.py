from storage import get_user, save_user
from yarn import total_length


# (1) Добавление записи в избранное или покупки
def add_saved(user_id, section, item):
    user = get_user(user_id)

    # Проверяем, есть ли уже такая запись
    if item in user[section]:
        return False

    user[section].append(item)
    save_user(user_id, user)

    return True


# (2) Получение сохранённых записей
def get_saved(user_id, section):
    user = get_user(user_id)

    return user[section]


# (3) Удаление сохранённой записи
def delete_saved(user_id, section, item):
    user = get_user(user_id)

    if item in user[section]:
        user[section].remove(item)
        save_user(user_id, user)

        return True

    return False


# (4) Формирование списка недостающей пряжи
def pattern_shopping(result):
    pattern = result["pattern"]
    yarns = result["yarns"]
    required = pattern["meters"]

    text = f"Пряжа для изделия: {pattern['name']}\n"

    # Вязание в одну нить
    if result["strands"] == 1:
        text += (
            f"Необходимо докупить: {result['missing']:g} м\n"
            f"Метраж на 100 г: примерно {yarns[0]['length']:g} м\n"
        )

    # Вязание одной пряжей в два сложения
    elif len(yarns) == 1:
        yarn = yarns[0]
        missing = max(0, required * 2 - total_length(yarn))

        text += f"{yarn['name']} — {yarn['color']}\n" f"Докупить: {missing:g} м\n"

    # Вязание двумя разными нитями
    else:
        for yarn in yarns:
            missing = max(0, required - total_length(yarn))

            if missing > 0:
                text += (
                    f"{yarn['name']} — {yarn['color']}\n" f"Докупить: {missing:g} м\n"
                )

    return text
