"""
Конфигурация приложения.
"""
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Настройки приложения."""
    
    # Базовые пути
    BASE_DIR: Path = Path(__file__).parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    
    # Пути к знаниям
    KNOWLEDGE_DIR: Path = DATA_DIR / "knowledge"
    KNOWLEDGE_INDEX_PATH: Path = KNOWLEDGE_DIR / "feldsher_index.json"
    PDF_HANDBOOK_PATH: Path = KNOWLEDGE_DIR / "feldsher_handbook.pdf"
    
    # Пути к БД
    DB_DIR: Path = DATA_DIR / "db"
    DOCTORS_DB_PATH: Path = DB_DIR / "doctors.json"
    SLOTS_DB_PATH: Path = DB_DIR / "slots.json"
    APPOINTMENTS_DB_PATH: Path = DB_DIR / "appointments.json"
    
    # Пути к чатам
    CHATS_DIR: Path = DATA_DIR / "chats"
    CHAT_SESSIONS_PATH: Path = CHATS_DIR / "chat_sessions.json"
    
    # Настройки LLM (Ollama)
    LLM_API_URL: str = "http://localhost:11434/api/generate"
    LLM_MODEL_NAME: str = "mistral:latest"
    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 500
    
    # Настройки RAG
    RAG_CHUNK_SIZE: int = 400
    RAG_TOP_K: int = 3
    EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Создаем глобальный экземпляр настроек
settings = Settings()

# Создаем необходимые директории
settings.KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)
settings.DB_DIR.mkdir(parents=True, exist_ok=True)
settings.CHATS_DIR.mkdir(parents=True, exist_ok=True)
