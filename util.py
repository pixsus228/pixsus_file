import os

_messages_cache = {}
_prompts_cache = {}

def _load_res(folder: str, name: str) -> str:
    path = f"resources/{folder}/{name}.txt"
    if os.path.exists(path):
        with open(path, "r", encoding="utf8") as f:
            return f.read()
    return ""

def load_message(name):
    if name not in _messages_cache:
        _messages_cache[name] = _load_res("messages", name)
    return _messages_cache[name]

def load_prompt(name):
    if name not in _prompts_cache:
        _prompts_cache[name] = _load_res("prompts", name)
    return _prompts_cache[name]

def dialog_user_info_to_str(user_data) -> str:
    mapper = {'language_from': 'З мови', 'language_to': 'На мову', 'text_to_translate': 'Текст'}
    return '\n'.join(f"{mapper.get(key, key)}: {value}" for key, value in user_data.items())