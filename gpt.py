import base64
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()


class ChatGptService:
    def __init__(self, token):
        # працюю через токен, os вже не потрібен тут
        self.client = AsyncOpenAI(api_key=token)
        self.history = {}

    def clear_history(self, user_id):
        # чищу пам'ять юзера
        if user_id in self.history:
            self.history[user_id] = []

    async def send_question(self, prompt_text: str, message_text: str, user_id=None) -> str:
        # API 1: Chat — виправив типізацію списку messages
        if user_id not in self.history:
            self.history[user_id] = []

        messages = []
        messages.append({"role": "system", "content": prompt_text})
        for msg in self.history[user_id][-10:]:
            messages.append(msg)
        messages.append({"role": "user", "content": message_text})

        completion = await self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages
        )
        answer = completion.choices[0].message.content

        self.history[user_id].append({"role": "user", "content": message_text})
        self.history[user_id].append({"role": "assistant", "content": answer})
        return answer

    async def speech_to_text(self, audio_file_path: str) -> str:
        # API 2: Whisper — без змін, тут все вірно
        with open(audio_file_path, "rb") as audio_file:
            transcription = await self.client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file
            )
        return transcription.text

    async def analyze_image(self, prompt: str, image_path: str) -> str:
        # API 3: Vision — виправив структуру для суворої типізації OpenAI
        with open(image_path, "rb") as image_file:
            base64_image = base64.b64encode(image_file.read()).decode('utf-8')

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                    }
                ]
            }
        ]

        response = await self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages
        )
        return response.choices[0].message.content