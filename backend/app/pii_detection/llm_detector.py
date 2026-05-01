from __future__ import annotations

import json
import uuid

import httpx

from app.config import KNOWLEDGE_DIR, OLLAMA_MODEL, OLLAMA_URL
from app.models import Finding
from app.pii_detection.schemas import AiResponse


class LlmDetector:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled

    async def detect(self, document_id: str, page: int, text: str) -> tuple[list[Finding], str | None]:
        if not self.enabled or not text.strip():
            return [], None
        prompt_path = KNOWLEDGE_DIR / "llm_system_prompt.md"
        system_prompt = prompt_path.read_text(encoding="utf-8") if prompt_path.exists() else ""
        user_prompt = f"Sida: {page}\nText:\n{text[:3000]}"
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    OLLAMA_URL,
                    json={
                        "model": OLLAMA_MODEL,
                        "prompt": f"{system_prompt}\n\n{user_prompt}",
                        "stream": False,
                        "format": "json",
                        "options": {"temperature": 0.1},
                    },
                )
                response.raise_for_status()
            raw = response.json().get("response", "{}")
            parsed = AiResponse.model_validate(json.loads(raw))
        except httpx.ConnectError:
            return [], "Ollama-analys hoppades över: Ollama svarar inte på localhost:11434. Starta Ollama om du vill använda qwen3:8b."
        except httpx.ReadTimeout:
            return [], "Ollama-analys hoppades över: qwen3:8b tog för lång tid. Appen fortsatte med regex, regler och OpenAI Privacy Filter."
        except Exception as exc:
            return [], f"Ollama-analys hoppades över: {type(exc).__name__}."

        findings: list[Finding] = []
        for item in parsed.findings:
            idx = text.lower().find(item.text.lower()) if item.text else -1
            findings.append(
                Finding(
                    id=str(uuid.uuid4()),
                    document_id=document_id,
                    page=page,
                    text=item.text,
                    category=item.category,
                    sensitivity=item.sensitivity,
                    confidence=item.confidence,
                    reason=item.reason,
                    recommended_action=item.recommended_action,
                    source="ollama:qwen3:8b",
                    legal_basis_hint=item.legal_basis_hint,
                    requires_human_review=True,
                    rects=[],
                )
            )
        return findings, None
