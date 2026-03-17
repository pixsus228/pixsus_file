import asyncio
import os
import time
import logging
from aiogram import Bot, Dispatcher, types, F, BaseMiddleware
from aiogram.filters import Command
from aiogram.types import FSInputFile, InlineKeyboardButton, KeyboardButton, ReplyKeyboardRemove
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.client.session.aiohttp import AiohttpSession
from gpt import ChatGptService
from util import load_message, load_prompt, BASE_DIR

# налаштував логування для відстеження стану системи
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# додав антиспам, щоб бот не ліг від частих запитів
class AntiSpamMiddleware(BaseMiddleware):
    def __init__(self, limit=1.0):
        self.limit = limit
        self.last_user_time = {}
        super().__init__()

    async def __call__(self, handler, event, data):
        uid = event.from_user.id
        now = time.time()
        if uid in self.last_user_time and now - self.last_user_time[uid] < self.limit:
            return
        self.last_user_time[uid] = now
        return await handler(event, data)


# ініціалізація бота (без проксі за вашим наказом)
bot = Bot(token=os.getenv("BOT_TOKEN"))
dp = Dispatcher()
dp.message.middleware(AntiSpamMiddleware())
gpt_service = ChatGptService(os.getenv("ChatGPT_TOKEN"))

user_data, user_scores = {}, {}


# --- блок клавіатур ---

def get_home_keyboard():
    # створив кнопку повернення додому
    return ReplyKeyboardBuilder().row(KeyboardButton(text="🏠 Головна")).as_markup(resize_keyboard=True)


def get_talk_keyboard():
    # зібрав кнопки героїв для режиму діалогу
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="Тарас Шевченко ✍️"), KeyboardButton(text="Степан Бандера 🛡️"))
    builder.row(KeyboardButton(text="Кузьма Скрябін 🎸"), KeyboardButton(text="Богдан Ступка 🎭"))
    builder.row(KeyboardButton(text="Леся Українка 🌿"), KeyboardButton(text="Валерій Залужний ⚔️"))
    builder.row(KeyboardButton(text="🏠 Головна"))
    return builder.as_markup(resize_keyboard=True)


def get_main_inline_keyboard():
    # головне меню вибору функцій
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🧠 Випадковий факт", callback_data="get_random"),
                InlineKeyboardButton(text="🤖 Запитати ChatGPT", callback_data="get_gpt"))
    builder.row(InlineKeyboardButton(text="👤 Поговорити з героєм", callback_data="get_talk"),
                InlineKeyboardButton(text="❓ Квіз", callback_data="get_quiz"))
    return builder.as_markup()


# --- основні обробники ---

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    # скинув бали та повернув у головне меню
    uid = message.from_user.id
    user_data[uid], user_scores[uid] = "main", 0
    photo = FSInputFile(str(BASE_DIR / "resources" / "images" / "main.jpg"))
    await message.answer_photo(photo=photo, caption="Система активна. /start", reply_markup=get_home_keyboard())
    await message.answer("Оберіть розділ:", reply_markup=get_main_inline_keyboard())


@dp.message(F.voice)
async def handle_voice(message: types.Message):
    # завантажив голосове, перевів у текст через whisper та відповів із захистом від помилок
    file_id = message.voice.file_id
    file_path = f"{file_id}.ogg"
    try:
        file = await bot.get_file(file_id)
        await bot.download_file(file.file_path, file_path)

        text = await gpt_service.speech_to_text(file_path)
        answer = await gpt_service.send_question(load_prompt("gpt"), text, message.from_user.id)
        await message.answer(f"🎤 Ви сказали: {text}\n\n🤖 GPT: {answer}", reply_markup=get_home_keyboard())
    except Exception as e:
        logger.error(f"Помилка Voice: {e}")
        await message.answer("⚠️ Сер, виникла помилка при обробці голосу. Спробуйте пізніше.")
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)


@dp.message(F.photo)
async def handle_photo(message: types.Message):
    # аналізую картинку через Vision API із захистом від помилок
    photo = message.photo[-1]
    file_path = f"{photo.file_id}.jpg"
    try:
        await message.answer("🔍 Аналізую зображення...")
        file = await bot.get_file(photo.file_id)
        await bot.download_file(file.file_path, file_path)

        res = await gpt_service.analyze_image("Опиши, що на фото українською мовою.", file_path)
        await message.answer(res, reply_markup=get_home_keyboard())
    except Exception as e:
        logger.error(f"Помилка Vision: {e}")
        await message.answer("⚠️ Не вдалося розпізнати фото. Перевірте з'єднання.")
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)


@dp.callback_query(F.data.startswith("get_") | F.data.startswith("quiz_"))
async def callbacks_handler(callback: types.CallbackQuery):
    # обробка всіх інлайн-кнопок
    uid, action = callback.from_user.id, callback.data.split("_")[1]

    if action == "random":
        photo = FSInputFile(str(BASE_DIR / "resources" / "images" / "random.jpg"))
        ans = await gpt_service.send_question(load_prompt("random"), "fact", uid)
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="Хочу ще факт", callback_data="get_random"),
                    InlineKeyboardButton(text="Закінчити", callback_data="get_start"))
        await callback.message.answer_photo(photo=photo, caption=ans, reply_markup=builder.as_markup())

    elif action == "gpt":
        user_data[uid] = "gpt"
        photo = FSInputFile(str(BASE_DIR / "resources" / "images" / "gpt.jpg"))
        await callback.message.answer_photo(photo=photo, caption=load_message("gpt"), reply_markup=get_home_keyboard())

    elif action == "talk":
        user_data[uid] = "talk_choice"
        await callback.message.answer(load_message("talk"), reply_markup=get_talk_keyboard())

    elif action == "quiz":
        user_data[uid], user_scores[uid] = "quiz", 0
        photo = FSInputFile(str(BASE_DIR / "resources" / "images" / "quiz.jpg"))
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="Python 🐍", callback_data="quiz_python"),
                    InlineKeyboardButton(text="Історія 🇺🇦", callback_data="quiz_history"))
        await callback.message.answer_photo(photo=photo, caption=load_message("quiz"), reply_markup=builder.as_markup())

    elif action in ["python", "history"]:
        gpt_service.clear_history(uid)
        ans = await gpt_service.send_question(load_prompt(f"quiz_{action}"), "start", uid)
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="A", callback_data="quiz_ans_A"),
                    InlineKeyboardButton(text="B", callback_data="quiz_ans_B"),
                    InlineKeyboardButton(text="C", callback_data="quiz_ans_C"))
        await callback.message.answer(ans, reply_markup=builder.as_markup())

    elif action == "ans":
        full_ans = await gpt_service.send_question(load_prompt("quiz"), callback.data.split("_")[2], uid)
        is_correct = any(w in full_ans.split('.')[0].lower() for w in ["правильно", "вірно", "так", "чудово"])
        if is_correct:
            user_scores[uid] += 1

        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="Наступне питання", callback_data=f"get_{user_data[uid]}"),
                    InlineKeyboardButton(text="Змінити тему", callback_data="get_quiz"))

        res = f"{'✅' if is_correct else '❌'} {full_ans}\n\n🏆 Бали: {user_scores[uid]}"
        await callback.message.answer(res, reply_markup=builder.as_markup())

    elif action == "start":
        await cmd_start(callback.message)

    await callback.answer()


@dp.message()
async def main_handler(message: types.Message):
    # обробка звичайних текстових повідомлень та вибору героїв
    uid, mode = message.from_user.id, user_data.get(message.from_user.id, "main")
    if message.text == "🏠 Головна":
        await cmd_start(message)
        return

    persona_map = {"Тарас Шевченко ✍️": "shevchenko", "Степан Бандера 🛡️": "bandera",
                   "Кузьма Скрябін 🎸": "kuzma", "Богдан Ступка 🎭": "stupka",
                   "Леся Українка 🌿": "ukrainka", "Валерій Залужний ⚔️": "zaluzhnyi"}

    if message.text in persona_map:
        user_data[uid] = f"talk_{persona_map[message.text]}"
        await message.answer("З'єдную...", reply_markup=ReplyKeyboardRemove())
        await message.answer_photo(
            photo=FSInputFile(str(BASE_DIR / "resources" / "images" / f"{persona_map[message.text]}.jpg")),
            caption=load_message(f"talk_{persona_map[message.text]}"), reply_markup=get_talk_keyboard())
    elif mode == "gpt" or mode.startswith("talk_"):
        ans = await gpt_service.send_question(load_prompt(mode), message.text, uid)
        await message.answer(ans, reply_markup=get_home_keyboard() if mode == "gpt" else get_talk_keyboard())


async def main():
    # запуск системи
    logger.info("🚀 LOSTVAYNE-LOQ активовано")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("🤖 Систему зупинено")