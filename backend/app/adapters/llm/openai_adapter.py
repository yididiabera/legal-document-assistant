from typing import Optional

from openai import OpenAI
from pydantic import BaseModel


class OpenAIAdapter:
    def __init__(self, api_key: str, timeout: float = 20.0):
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in .env")
        self.client = OpenAI(api_key=api_key, max_retries=0, timeout=timeout)

    def parse(self, model: str, instructions: str, user_input: str, schema: type[BaseModel]) -> Optional[BaseModel]:
        response = self.client.responses.parse(
            model=model,
            input=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": user_input},
            ],
            text_format=schema,
        )
        return response.output_parsed

    def create(self, model: str, instructions: str, user_input: str):
        return self.client.responses.create(model=model, instructions=instructions, input=user_input)

    @staticmethod
    def is_auth_error(exc: Exception) -> bool:
        text = str(exc).lower()
        return "401" in text or "403" in text or "api key" in text or "unauthorized" in text or "permission" in text

    @staticmethod
    def is_rate_limit_error(exc: Exception) -> bool:
        text = str(exc).lower()
        return "429" in text or "rate limit" in text or "quota" in text

