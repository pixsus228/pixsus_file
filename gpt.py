from openai import OpenAI
import httpx

class ChatGptService:
    def __init__(self, token):
        # Налаштовую httpx клієнт через проксі для стабільності на Windows
        self.client = OpenAI(
            api_key=token,
            http_client=httpx.Client(proxy="http://18.199.183.77:49232")
        )

    async def send_question(self, prompt_text: str, message_text: str, model="gpt-3.5-turbo") -> str:
        # Прямий мапінг для OpenAI моделей
        target_model = model if model in ["gpt-3.5-turbo", "gpt-4o-mini"] else "gpt-3.5-turbo"

        completion = self.client.chat.completions.create(
            model=target_model,
            messages=[
                {"role": "system", "content": prompt_text},
                {"role": "user", "content": message_text}
            ],
            max_tokens=2000
        )
        return completion.choices[0].message.content