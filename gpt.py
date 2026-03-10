import httpx
import logging
from openai import AsyncOpenAI
from credentials import PROXY_URL

# налаштував логер для ШІ
logger = logging.getLogger(__name__)


class ChatGptService:
    def __init__(self, token):
        # підключив клієнт через проксі
        self.client = AsyncOpenAI(api_key=token, http_client=httpx.AsyncClient(proxy=PROXY_URL))
        # записав історію діалогів у пам'ять
        self.history = {}

    async def send_question(self, prompt_text: str, message_text: str, user_id=None) -> str:
        # ініціалізував юзера в пам'яті
        if user_id not in self.history:
            self.history[user_id] = []

        # збираю контекст (системний промпт + 10 останніх реплік)
        messages = [{"role": "system", "content": prompt_text}]
        messages.extend(self.history[user_id][-10:])
        messages.append({"role": "user", "content": message_text})

        try:
            # відправив запит нейронці
            completion = await self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                max_completion_tokens=800
            )
            answer = completion.choices[0].message.content

            # записав відповідь для контексту
            self.history[user_id].append({"role": "user", "content": message_text})
            self.history[user_id].append({"role": "assistant", "content": answer})
            return answer
        except Exception as e:
            logger.error(f"GPT Error: {e}")
            return "Виникла помилка. Спробуйте пізніше."

    # чищу пам'ять за запитом
    def clear_history(self, user_id):
        if user_id in self.history:
            self.history[user_id] = []