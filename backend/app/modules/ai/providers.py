"""Multi-provider LLM abstraction: Ollama (local), DeepSeek, OpenAI, Gemini."""
from abc import ABC, abstractmethod
import ssl
from typing import Any, Dict, List, Optional

import certifi
import httpx

from app.core.config import get_settings


class ProviderConfigError(RuntimeError):
    """Raised transparently when a selected LLM provider is not configured or unreachable."""


class LLMProvider(ABC):
    name: str

    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str, model: Optional[str] = None) -> str:
        raise NotImplementedError


class OllamaProvider(LLMProvider):
    name = "ollama"

    async def generate(self, system_prompt: str, user_prompt: str, model: Optional[str] = None) -> str:
        settings = get_settings()
        target_model = model or settings.ollama_model
        url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
        payload = {
            "model": target_model,
            "stream": False,
            "options": {"temperature": 0.1},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return str(data.get("message", {}).get("content") or "").strip()
        except Exception as exc:
            raise ProviderConfigError(
                f"No se pudo conectar con Ollama local en {settings.ollama_base_url} (modelo '{target_model}'): {exc}"
            ) from exc


class OpenAICompatibleProvider(LLMProvider):
    def __init__(self, name: str, base_url: str, api_key: str, default_model: str) -> None:
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.default_model = default_model

    async def generate(self, system_prompt: str, user_prompt: str, model: Optional[str] = None) -> str:
        if not self.api_key:
            raise ProviderConfigError(
                f"El proveedor '{self.name}' no tiene API key configurada en el entorno (.env)."
            )
        target_model = model or self.default_model
        ssl_ctx = ssl.create_default_context(cafile=certifi.where())
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": target_model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=45.0, verify=ssl_ctx) as client:
                resp = await client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return str(data["choices"][0]["message"]["content"]).strip()
        except Exception as exc:
            raise ProviderConfigError(f"Error consultando proveedor '{self.name}': {exc}") from exc


class GeminiProvider(LLMProvider):
    name = "gemini"

    async def generate(self, system_prompt: str, user_prompt: str, model: Optional[str] = None) -> str:
        settings = get_settings()
        if not settings.gemini_api_key:
            raise ProviderConfigError("El proveedor 'gemini' no tiene GEMINI_API_KEY configurada en el entorno (.env).")
        target_model = model or "gemini-2.0-flash"
        ssl_ctx = ssl.create_default_context(cafile=certifi.where())
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{target_model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.1},
        }
        try:
            async with httpx.AsyncClient(timeout=45.0, verify=ssl_ctx) as client:
                resp = await client.post(url, params={"key": settings.gemini_api_key}, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return str(data["candidates"][0]["content"]["parts"][0]["text"]).strip()
        except Exception as exc:
            raise ProviderConfigError(f"Error consultando Gemini API: {exc}") from exc


def list_providers_status() -> List[Dict[str, Any]]:
    settings = get_settings()
    return [
        {
            "id": "deterministic",
            "label": "Motor Determinístico Verificado (Sin LLM)",
            "type": "local_rules",
            "configured": True,
            "default_model": "nexora-deterministic-v1",
            "description": "Genera resúmenes, clasificación sectorial y trazabilidad 100% desde registros oficiales sin dependencia de LLM.",
        },
        {
            "id": "ollama",
            "label": "Ollama (Modelos Locales)",
            "type": "local_llm",
            "configured": bool(settings.ollama_base_url),
            "default_model": settings.ollama_model,
            "description": f"Inferencia privada local en {settings.ollama_base_url}.",
        },
        {
            "id": "deepseek",
            "label": "DeepSeek API",
            "type": "external_llm",
            "configured": bool(settings.deepseek_api_key),
            "default_model": "deepseek-chat",
            "description": "Requiere DEEPSEEK_API_KEY en .env.",
        },
        {
            "id": "openai",
            "label": "OpenAI API",
            "type": "external_llm",
            "configured": bool(settings.openai_api_key),
            "default_model": "gpt-4o-mini",
            "description": "Requiere OPENAI_API_KEY en .env.",
        },
        {
            "id": "gemini",
            "label": "Google Gemini API",
            "type": "external_llm",
            "configured": bool(settings.gemini_api_key),
            "default_model": "gemini-2.0-flash",
            "description": "Requiere GEMINI_API_KEY en .env.",
        },
    ]


def get_llm_provider(provider_id: str) -> LLMProvider:
    settings = get_settings()
    pid = provider_id.lower().strip()
    if pid == "ollama":
        return OllamaProvider()
    if pid == "deepseek":
        return OpenAICompatibleProvider(
            name="deepseek",
            base_url="https://api.deepseek.com/v1",
            api_key=settings.deepseek_api_key,
            default_model="deepseek-chat",
        )
    if pid == "openai":
        return OpenAICompatibleProvider(
            name="openai",
            base_url="https://api.openai.com/v1",
            api_key=settings.openai_api_key,
            default_model="gpt-4o-mini",
        )
    if pid == "gemini":
        return GeminiProvider()
    raise ProviderConfigError(f"Proveedor de IA no soportado: '{provider_id}'")
