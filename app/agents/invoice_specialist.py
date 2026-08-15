import httpx
import json
from app.core.config import settings
from app.models.schemas import InvoiceData


class InvoiceSpecialist:
    def __init__(self):
        self.api_key = settings.zhipuai_api_key
        self.base_url = settings.zhipuai_base_url.rstrip("/")
        self.model = settings.zhipuai_model
        self.prompt = self._load_prompt()

    def _load_prompt(self) -> str:
        with open("prompts/invoice_specialist.txt", "r", encoding="utf-8") as f:
            return f.read()

    async def extract(self, document_text: str) -> InvoiceData:
        if not self.api_key:
            raise RuntimeError("ZHIPUAI_API_KEY is not configured")

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": self.prompt},
                        {"role": "user", "content": f"Extract invoice fields from this document:\n\n{document_text[:6000]}"},
                    ],
                    "temperature": 0,
                    "response_format": {"type": "json_object"},
                },
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            return InvoiceData(**parsed)
