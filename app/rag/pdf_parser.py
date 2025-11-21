"""
Парсинг PDF справочников.
"""
from pathlib import Path
from typing import List

import PyPDF2


def extract_text_from_pdf(pdf_path: Path) -> str:
    """
    Извлекает текст из PDF файла.
    
    Args:
        pdf_path: Путь к PDF файлу
        
    Returns:
        Извлеченный текст
    """
    text = ""
    
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            for page_num, page in enumerate(pdf_reader.pages):
                page_text = page.extract_text()
                if page_text:
                    text += f"\n--- Страница {page_num + 1} ---\n"
                    text += page_text
                    
    except Exception as e:
        print(f"Ошибка при парсинге PDF: {e}")
        return ""
    
    return text


def split_text_into_chunks(text: str, chunk_size: int = 400, overlap: int = 50) -> List[str]:
    """
    Разбивает текст на фрагменты с перекрытием.
    
    Args:
        text: Исходный текст
        chunk_size: Размер фрагмента в символах
        overlap: Размер перекрытия между фрагментами
        
    Returns:
        Список фрагментов
    """
    chunks = []
    start = 0
    text_length = len(text)
    
    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end]
        
        # Пытаемся разбить по границам предложений
        if end < text_length:
            last_period = chunk.rfind('.')
            last_newline = chunk.rfind('\n')
            split_point = max(last_period, last_newline)
            
            if split_point > chunk_size // 2:  # Если нашли хорошую точку разбиения
                chunk = chunk[:split_point + 1]
                end = start + split_point + 1
        
        chunks.append(chunk.strip())
        start = end - overlap
    
    return [c for c in chunks if len(c) > 50]  # Фильтруем слишком короткие