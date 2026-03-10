import asyncio
import logging
import os
import time
from logging.handlers import RotatingFileHandler
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import FSInputFile, InlineKeyboardButton, KeyboardButton, BotCommand
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from credentials import BOT_TOKEN, ChatGPT_TOKEN, ADMIN_ID
from gpt import ChatGptService
from util import load_message, load_prompt

# налаштував логи для відстеження помилок системи
logger = logging.getLogger()
logger.setLevel(logging.INFO)
file_handler = RotatingFileHandler('.system_err.log', maxBytes=1024 * 1024, backupCount=2, encoding='utf-8')
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(file_handler)
logger.addHandler(logging.StreamHandler())

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
gpt_service = ChatGptService(ChatGPT_TOKEN)

user_data = {}
last_request_time = {}


# записав кнопки головного меню
def get_main_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Випадковий факт 🧠", callback_data="mode_random"))
    builder.row(InlineKeyboardButton(text="Запитати ChatGPT 🤖", callback_data="mode_gpt"))
    builder.row(InlineKeyboardButton(text="Спілкування 👤", callback_data="mode_talk"))
    builder.row(InlineKeyboardButton(text="Квіз знань ❓", callback_data="mode_quiz"))
    return builder.as_markup()


# зробив вибір тем для квізу
def get_quiz_topics_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Історія 📜", callback_data="q_history"),
                InlineKeyboardButton(text="Технології 💻", callback_data="q_tech"))
    builder.row(InlineKeyboardButton(text="Культура 🎨", callback_data="q_culture"))
    return builder.as_markup()


# додав список персонажів для спілкування
def get_talk_reply_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="Тарас Шевченко ✍️"), KeyboardButton(text="Степан Бандера 🛡️"))
    builder.row(KeyboardButton(text="Кузьма Скрябін 🎸"), KeyboardButton(text="Богдан Ступка 🎭"))
    builder.row(KeyboardButton(text="Леся Українка 🌿"), KeyboardButton(text="Валерій Залужний ⚔️"))
    builder.row(KeyboardButton(text="🏠 Головна"), KeyboardButton(text="🛑 Стоп"))
    return builder.as_markup(resize_keyboard=True)


# базові кнопки навігації
def get_default_reply_keyboard(is_admin=False):
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="🏠 Головна"), KeyboardButton(text="🛑 Стоп"))
    if is_admin: builder.row(KeyboardButton(text="⚙️ Адмінка"))
    return builder.as_markup(resize_keyboard=True)


# імітую процес друку тексту
async def keep_typing(chat_id):
    try:
        for _ in range(7):
            await bot.send_chat_action(chat_id, "typing")
            await asyncio.sleep(4)
    except:
        pass


# отримую відповідь від нейронки
async def get_gpt_answer(prompt, user_text, uid):
    try:
        return await asyncio.wait_for(gpt_service.send_question(prompt, user_text, user_id=uid), timeout=25.0)
    except asyncio.TimeoutError:
        return "⚠️ Система перевантажена. Спробуйте пізніше."
    except Exception as e:
        logger.error(f"GPT Error: {e}")
        return "❌ Помилка модуля інтелекту."


# чищу запити від спаму
def check_spam(uid):
    now = time.time()
    if uid in last_request_time and now - last_request_time[uid] < 0.8:
        return True
    last_request_time[uid] = now
    return False


# показую головний екран бота
async def show_main_menu(message: types.Message):
    text = load_message('main')
    kb = get_main_keyboard()
    try:
        await message.answer_photo(photo=FSInputFile("resources/images/main.jpg"), caption=text, reply_markup=kb)
    except:
        await message.answer(text, reply_markup=kb)


# --- ОБРОБНИКИ КОМАНД ТА КНОПОК ---

@dp.callback_query(F.data == "mode_gpt")
async def cb_gpt(callback: types.CallbackQuery):
    if check_spam(callback.from_user.id): return
    await callback.answer()
    user_data[callback.from_user.id] = {'mode': 'gpt'}

    photo_path = "resources/images/gpt.jpg"
    welcome_text = "🤖 Режим ChatGPT активовано. Напишіть ваше запитання."
    if os.path.exists(photo_path):
        await callback.message.answer_photo(photo=FSInputFile(photo_path), caption=welcome_text)
    else:
        await callback.message.answer(welcome_text)


@dp.message()
async def main_handler(message: types.Message):
    uid = message.from_user.id
    if check_spam(uid):
        try:
            await message.reply("⏳ Зачекайте секунду.")
        except:
            pass
        return

    text = message.text
    if not text: return

    if text == "🏠 Головна":
        user_data[uid] = {'mode': 'default'}
        await show_main_menu(message)
        return
    if text == "🛑 Стоп":
        user_data[uid] = {'mode': 'default'}
        gpt_service.clear_history(uid)
        await message.answer("Діалог завершено.", reply_markup=get_default_reply_keyboard(uid == ADMIN_ID))
        return

    # перевірка активних режимів ШІ
    config = user_data.get(uid, {'mode': 'default'})
    if config['mode'] in ['talk', 'quiz', 'gpt']:
        asyncio.create_task(keep_typing(message.chat.id))
        if config['mode'] == 'talk':
            prompt = load_prompt(f"talk_{config.get('persona', 'shevchenko')}")
        elif config['mode'] == 'quiz':
            prompt = load_prompt('quiz')
        elif config['mode'] == 'gpt':
            prompt = load_prompt('gpt')

        answer = await get_gpt_answer(prompt, text, uid)
        if answer: await message.answer(answer)
    else:
        if text == "/start":
            await cmd_start(message)
        else:
            await message.answer("Оберіть режим у меню.")


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await bot.set_my_commands(
        [BotCommand(command="start", description="Головна"), BotCommand(command="stop", description="Стоп")])
    await show_main_menu(message)
    await message.answer("Я до вашої допомоги.",
                         reply_markup=get_default_reply_keyboard(message.from_user.id == ADMIN_ID))


async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())