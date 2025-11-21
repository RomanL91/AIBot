"""
Dependency Injection для FastAPI.
"""
from functools import lru_cache

from app.config import settings
from app.rag.retriever import Retriever
from app.services.dialogue_engine import DialogueEngine


@lru_cache()
def get_retriever() -> Retriever:
    """
    Создает и кэширует экземпляр Retriever.
    
    Returns:
        Retriever instance
    """
    return Retriever()


@lru_cache()
def get_dialogue_engine() -> DialogueEngine:
    """
    Создает и кэширует экземпляр DialogueEngine.
    
    Returns:
        DialogueEngine instance
    """
    retriever = get_retriever()
    return DialogueEngine(retriever=retriever)