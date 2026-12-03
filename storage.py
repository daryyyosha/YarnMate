import json
import os

# Путь к файлу с пользовательскими данными
file_path = os.path.join(os.path.dirname(__file__), "data", "users.json")


# Чтение пользовательских данных
def load_data():
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        return data

    return {}


# Сохранение пользовательских данных
def save_data(data):
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


# Получение данных конкретного пользователя
def get_user(user_id):
    data = load_data()
    user_id = str(user_id)

    # Если пользователь новый, создаём его коллекцию
    if user_id not in data:
        data[user_id] = {"yarns": [], "favorites": [], "shopping": []}
        save_data(data)

    return data[user_id]


# Обновление данных пользователя
def save_user(user_id, user_data):
    data = load_data()
    data[str(user_id)] = user_data
    save_data(data)
