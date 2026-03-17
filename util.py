import os
from pathlib import Path

# визначив корінь проекту
BASE_DIR = Path(__file__).resolve().parent

def _load_res(folder: str, name: str) -> str:
    path = BASE_DIR / "resources" / folder / f"{name}.txt"
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""

def load_message(name):
    # завантажив текст інтерфейсу
    return _load_res("messages", name)

def load_prompt(name):
    # витягнув інструкцію ШІ
    return _load_res("prompts", name)