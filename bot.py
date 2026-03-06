import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton, BotCommand, ReplyKeyboardMarkup, \
    KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
# тягну всі ключі з одного місця
from credentials import BOT_TOKEN, ChatGPT_TOKEN, ADMIN_ID
from gpt import ChatGptService
from util import load_message, load_prompt

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
chat_gpt = ChatGptService(ChatGPT_TOKEN)

# тут лежать дані користувачів
user_data = {}
# словник для збереження ID фотографій
photo_ids = {}


def get_user_config(user_id):
    if user_id not in user_data:
        user_data[user_id] = {'model': 'gpt-3.5-turbo', 'mode': 'default', 'persona': None}
    return user_data[user_id]


# список героїв для чату
def get_talk_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Степан Бандера 🛡️", callback_data="talk_bandera"))
    builder.row(InlineKeyboardButton(text="Кузьма Скрябін 🎸", callback_data="talk_kuzma"))
    builder.row(InlineKeyboardButton(text="Богдан Ступка 🎭", callback_data="talk_stupka"))
    builder.row(InlineKeyboardButton(text="Леся Українка 🌿", callback_data="talk_ukrainka"))
    builder.row(InlineKeyboardButton(text="Валерій Залужний ⚔️", callback_data="talk_zaluzhnyi"))
    builder.row(InlineKeyboardButton(text="Назад 🔙", callback_data="back_to_main"))
    return builder.as_markup()


# головні кнопки під повідомленням
def get_main_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Випадковий факт 🧠", callback_data="mode_random"))
    builder.row(InlineKeyboardButton(text="Спілкування 👤", callback_data="mode_talk"))
    return builder.as_markup()


# великі кнопки біля клавіатури
def get_reply_keyboard(is_admin=False):
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="🏠 Головна"), KeyboardButton(text="👤 Спілкування"))
    builder.row(KeyboardButton(text="🧠 Факт"), KeyboardButton(text="🛑 Стоп"))

    # показую адмінку тільки мені
    if is_admin:
        builder.row(KeyboardButton(text="⚙️ Адмінка (Секретно)"))

    return builder.as_markup(resize_keyboard=True)


# налаштовую меню зліва біля скріпки
async def setup_commands(bot: Bot, user_id: int):
    commands = [
        BotCommand(command="start", description="Головне меню"),
        BotCommand(command="talk", description="Спілкування"),
        BotCommand(command="random", description="Цікавий факт"),
        BotCommand(command="stop", description="Зупинити")
    ]
    if user_id == ADMIN_ID:
        commands.append(BotCommand(command="admin", description="⚙️ Керування системою"))

    await bot.set_my_commands(commands, scope=types.BotCommandScopeChat(chat_id=user_id))


@dp.message(Command("start"))
async def start(message: types.Message):
    # запускаю головне меню і перевіряю чи я адмін
    is_admin = (message.from_user.id == ADMIN_ID)
    await setup_commands(bot, message.from_user.id)

    text = load_message('main')
    photo_file = FSInputFile("resources/images/main.jpg")

    kb = get_main_keyboard()
    reply_kb = get_reply_keyboard(is_admin)

    try:
        await message.answer_photo(photo=photo_file, caption=text, reply_markup=kb)
        await message.answer("Система LOSTVAYNE-LOQ активна.", reply_markup=reply_kb)
    except:
        await message.answer(text, reply_markup=kb)
        await message.answer("Система LOSTVAYNE-LOQ активна.", reply_markup=reply_kb)


@dp.message(Command("talk"))
@dp.callback_query(F.data == "mode_talk")
async def talk_mode(update: types.Message | types.CallbackQuery):
    # відкриваю меню вибору героїв
    text = "З ким хочете поговорити?"
    kb = get_talk_keyboard()

    if isinstance(update, types.Message):
        await update.answer(text, reply_markup=kb)
    else:
        # прибираю старе фото щоб було чисто
        await update.message.delete()
        await update.message.answer(text, reply_markup=kb)
        await update.answer()


@dp.callback_query(F.data.startswith("talk_"))
async def set_persona(callback: types.CallbackQuery):
    # вибираю персонажа для чату
    persona = callback.data.split("_")[1]
    config = get_user_config(callback.from_user.id)
    config['persona'] = persona
    config['mode'] = 'talk'

    # видалив меню вибору
    await callback.message.delete()

    # завантажив опис та шлях до картинки
    info_text = load_message(f"talk_{persona}")
    photo_path = f"resources/images/{persona}.jpg"

    # якщо тексту немає - пишу стандартно
    if not info_text:
        info_text = "Герой активований та чекає на ваші запитання."

    # Перевіряю, чи є ID фотографії в кеші
    if persona in photo_ids:
        # шлю миттєво по ID
        await callback.message.answer_photo(photo=photo_ids[persona], caption=f"{info_text}\n\n✅ Режим активовано. Можете писати повідомлення.")
    else:
        try:
            # шлю файл і зберігаю його ID на майбутнє
            msg = await callback.message.answer_photo(
                photo=FSInputFile(photo_path),
                caption=f"{info_text}\n\n✅ Режим активовано. Можете писати повідомлення."
            )
            photo_ids[persona] = msg.photo[-1].file_id
        except Exception:
            # якщо картинку не знайшов - шлю просто текст
            await callback.message.answer(f"{info_text}\n\n✅ Режим активовано. Можете писати повідомлення.")

    await callback.answer()


@dp.callback_query(F.data == "mode_random")
async def random_fact(callback: types.CallbackQuery):
    # прошу ШІ придумати факт
    prompt = load_prompt('random')
    answer = await chat_gpt.send_question(prompt, "Напиши факт")
    await callback.message.answer(answer)
    await callback.answer()


@dp.callback_query(F.data == "back_to_main")
async def back(callback: types.CallbackQuery):
    # вертаюся в головне меню
    await callback.message.delete()
    await start(callback.message)


@dp.message(Command("stop"))
async def stop(message: types.Message):
    # вимикаю режим чату
    config = get_user_config(message.from_user.id)
    config['mode'] = 'default'
    config['persona'] = None
    await message.answer("Чат вимкнено. Повертаюся назад.")
    await start(message)


@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    # моя секретна панель
    if message.from_user.id == ADMIN_ID:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📢 Зробити розсилку", callback_data="admin_broadcast")]
        ])
        await message.answer("Панель адміна відкрита. Що робимо?", reply_markup=kb)
    else:
        await message.answer("Доступ закритий.")


@dp.callback_query(F.data == "admin_broadcast")
async def start_broadcast(callback: types.CallbackQuery):
    # готуюсь розсилати текст
    if callback.from_user.id == ADMIN_ID:
        user_data[callback.from_user.id]['mode'] = 'broadcast_waiting'
        await callback.message.answer("Напишіть текст для розсилки:")
        await callback.answer()


# реакція на великі кнопки під смайликом
@dp.message(F.text == "🏠 Головна")
async def main_menu_button(message: types.Message):
    await start(message)


@dp.message(F.text == "👤 Спілкування")
async def talk_menu_button(message: types.Message):
    await talk_mode(message)


@dp.message(F.text == "🧠 Факт")
async def random_fact_button(message: types.Message):
    prompt = load_prompt('random')
    answer = await chat_gpt.send_question(prompt, "Напиши факт")
    await message.answer(answer)


@dp.message(F.text == "🛑 Стоп")
async def stop_button(message: types.Message):
    await stop(message)


@dp.message(F.text == "⚙️ Адмінка (Секретно)")
async def admin_button(message: types.Message):
    await admin_panel(message)


@dp.message()
async def talk_handler(message: types.Message):
    # обробляю всі повідомлення
    user_id = message.from_user.id
    config = get_user_config(user_id)

    # якщо я адмін і роблю розсилку
    if config.get('mode') == 'broadcast_waiting' and user_id == ADMIN_ID:
        count = 0
        for uid in user_data.keys():
            try:
                await bot.send_message(uid, f"📢 ПОВІДОМЛЕННЯ:\n\n{message.text}")
                count += 1
            except:
                pass
        config['mode'] = 'default'
        await message.answer(f"Готово. Розіслав {count} людям.")
        return

    # якщо ввімкнений режим розмови
    if config.get('mode') == 'talk':
        prompt = load_prompt(f"talk_{config['persona']}")
        answer = await chat_gpt.send_question(prompt, message.text)
        await message.answer(answer)
    else:
        await message.answer("Натисніть /start або виберіть кнопку.")


async def main():
    # видаляю чергу і запускаю
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())