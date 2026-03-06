import os

# Словники для зберігання вже завантажених даних (Кеш)
_messages_cache = {}
_prompts_cache = {}

# перероблюю дані юзера в текст
def dialog_user_info_to_str(user_data) -> str:
    mapper = {
        'language_from': 'Мова оригіналу',
        'language_to': 'Мова перекладу',
        'text_to_translate': 'Текст для перекладу'
    }
    return '\n'.join(f"{mapper.get(key, key)}: {value}" for key, value in user_data.items())

# тягну тексти з папок (базова функція)
def _load_res(folder: str, name: str) -> str:
    path = f"resources/{folder}/{name}.txt"
    if os.path.exists(path):
        with open(path, "r", encoding="utf8") as f:
            return f.read()
    return ""

# прискорене завантаження повідомлень
def load_message(name):
    if name not in _messages_cache:
        # завантажив один раз і запам'ятав
        _messages_cache[name] = _load_res("messages", name)
    return _messages_cache[name]

# прискорене завантаження промптів
def load_prompt(name):
    if name not in _prompts_cache:
        # завантажив один раз і запам'ятав
        _prompts_cache[name] = _load_res("prompts", name)
    return _prompts_cache[name]