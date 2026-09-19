from functools import lru_cache
from typing import Optional
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from app.core.config import get_settings

settings = get_settings()

class LLMFactory:
    """Provides instantiated ChatModel instances configured for Google Gemini."""

    @staticmethod
    def get_chat_model(
        temperature: float = 0.0,
        model_name: Optional[str] = None,
    ) -> BaseChatModel:
        api_key = settings.GOOGLE_API_KEY 
        return ChatGoogleGenerativeAI(
            model=model_name or "gemini-3.1-flash-lite-preview",
            temperature=temperature,
            api_key=api_key,
            convert_system_message_to_human=True,
        )