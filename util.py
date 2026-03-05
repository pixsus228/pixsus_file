import os

# Моя функція для перетворення даних юзера в читабельний текст
def dialog_user_info_to_str(user_data) -> str:
    mapper = {
        'language_from': 'Мова оригіналу',
        'language_to': 'Мова перекладу',
        'text_to_translate': 'Текст для перекладу'
    }
    return '\n'.join(f"{mapper.get(key, key)}: {value}" for key, value in user_data.items())

# Універсальний завантажувач ресурсів з LOSTVAYNE-LOQ
def _load_res(folder: str, name: str) -> str:
    path = f"resources/{folder}/{name}.txt"
    if os.path.exists(path):
        with open(path, "r", encoding="utf8") as f:
            return f.read()
    return ""

def load_message(name):
    return _load_res("messages", name)

def load_prompt(name):
    return _load_res("prompts", name)