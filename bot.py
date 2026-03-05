import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton, BotCommand
from aiogram.utils.keyboard import InlineKeyboardBuilder
from credentials import BOT_TOKEN, ChatGPT_TOKEN
from gpt import ChatGptService
from util import load_message, load_prompt

# щоб бачити помилки в консолі
logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
chat_gpt = ChatGptService(ChatGPT_TOKEN)

# тут зберігаю налаштування юзерів
user_data = {}

def get_user_config(user_id):
    if user_id not in user_data:
        user_data[user_id] = {'model': 'gpt-3.5-turbo', 'mode': 'default', 'persona': None}
    return user_data[user_id]

# кнопки для вибору героїв
def get_talk_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Степан Бандера 🛡️", callback_data="talk_bandera"))
    builder.row(InlineKeyboardButton(text="Кузьма Скрябін 🎸", callback_data="talk_kuzma"))
    builder.row(InlineKeyboardButton(text="Богдан Ступка 🎭", callback_data="talk_stupka"))
    builder.row(InlineKeyboardButton(text="Леся Українка 🌿", callback_data="talk_ukrainka"))
    builder.row(InlineKeyboardButton(text="Валерій Залужний ⚔️", callback_data="talk_zaluzhnyi"))
    builder.row(InlineKeyboardButton(text="Назад 🔙", callback_data="back_to_main"))
    return builder.as_markup()

# кнопки головного меню
def get_main_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Випадковий факт 🧠", callback_data="mode_random"))
    builder.row(InlineKeyboardButton(text="Спілкування 👤", callback_data="mode_talk"))
    return builder.as_markup()

# додаю команди в меню біля скріпки
async def setup_commands(bot: Bot):
    commands = [
        BotCommand(command="start", description="Головне меню"),
        BotCommand(command="talk", description="Спілкування"),
        BotCommand(command="stop", description="Зупинити"),
        BotCommand(command="random", description="Цікавий факт")
    ]
    await bot.set_my_commands(commands)

@dp.message(Command("start"))
async def start(message: types.Message):
    # запускаю головне вікно
    text = load_message('main')
    photo_file = FSInputFile("resources/images/main.jpg")
    kb = get_main_keyboard()
    try:
        await message.answer_photo(photo=photo_file, caption=text, reply_markup=kb)
    except:
        await message.answer(text, reply_markup=kb)

@dp.message(Command("talk"))
@dp.callback_query(F.data == "mode_talk")
async def talk_mode(update: types.Message | types.CallbackQuery):
    # відкриваю вибір героїв
    text = "З ким хочете поговорити?"
    kb = get_talk_keyboard()
    if isinstance(update, types.Message):
        await update.answer(text, reply_markup=kb)
    else:
        await update.message.edit_text(text=text, reply_markup=kb)

@dp.callback_query(F.data.startswith("talk_"))
async def set_persona(callback: types.CallbackQuery):
    # вибираю персонажа
    persona = callback.data.split("_")[1]
    config = get_user_config(callback.from_user.id)
    config['persona'] = persona
    config['mode'] = 'talk'
    await callback.message.edit_text(text=f"Ви вибрали персонажа. Можна писати повідомлення.")
    await callback.answer()

@dp.callback_query(F.data == "mode_random")
async def random_fact(callback: types.CallbackQuery):
    # прошу штучний інтелект написати факт
    prompt = load_prompt('random')
    answer = await chat_gpt.send_question(prompt, "Напиши факт")
    await callback.message.answer(answer)
    await callback.answer()

@dp.callback_query(F.data == "back_to_main")
async def back(callback: types.CallbackQuery):
    # повертаюсь назад
    await callback.message.delete()
    await start(callback.message)

@dp.message(Command("stop"))
async def stop(message: types.Message):
    # вимикаю режим спілкування
    config = get_user_config(message.from_user.id)
    config['mode'] = 'default'
    await message.answer("Режим спілкування вимкнено.")

@dp.message()
async def talk_handler(message: types.Message):
    # обробка звичайних повідомлень
    config = get_user_config(message.from_user.id)
    if config.get('mode') == 'talk':
        prompt = load_prompt(f"talk_{config['persona']}")
        answer = await chat_gpt.send_question(prompt, message.text)
        await message.answer(answer)
    else:
        await message.answer("Скористайтеся меню або натисніть /start")

async def main():
    # запуск всього бота
    await setup_commands(bot)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())