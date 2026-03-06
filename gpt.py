from openai import OpenAI
import httpx
from credentials import PROXY_URL # імпорт проксі з секретів

class ChatGptService:
    def __init__(self, token):
        # підключаю проксі щоб не було багів
        self.client = OpenAI(
            api_key=token,
            http_client=httpx.Client(proxy=PROXY_URL)
        )

    async def send_question(self, prompt_text: str, message_text: str, model="gpt-3.5-turbo") -> str:
        # вибираю модель і відправляю питання
        target_model = model if model in ["gpt-3.5-turbo", "gpt-4o-mini"] else "gpt-3.5-turbo"

        try:
            completion = self.client.chat.completions.create(
                model=target_model,
                messages=[
                    {"role": "system", "content": prompt_text},
                    {"role": "user", "content": message_text}
                ],
                max_tokens=2000
            )
            return completion.choices[0].message.content
        except Exception as e:
            return f"Помилка: {str(e)}"