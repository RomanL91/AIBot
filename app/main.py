"""
FastAPI приложение - точка входа.
"""
import uuid
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.dependencies import get_dialogue_engine
from app.mcp_tools.doctors import doctor_tools
from app.models.chat import BookingRequest, ChatRequest, ChatResponse
from app.rag.index_builder import build_index_if_needed
from app.services.dialogue_engine import DialogueEngine, save_chat_session

# Создаем FastAPI приложение
app = FastAPI(
    title="Медицинский чат-ассистент",
    description="Демо-сервис с RAG и записью к врачу",
    version="1.0.0"
)

# Настройка шаблонов и статики
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")


@app.on_event("startup")
async def startup_event():
    """Инициализация при запуске приложения."""
    print("\n" + "="*60)
    print("Запуск медицинского чат-ассистента")
    print("="*60)
    
    # Проверяем/строим индекс
    build_index_if_needed()
    
    # Инициализируем компоненты
    get_dialogue_engine()
    
    print("✓ Приложение готово к работе")
    print("="*60 + "\n")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """
    Главная страница с чатом.
    
    Args:
        request: FastAPI Request
        
    Returns:
        HTML страница
    """
    return templates.TemplateResponse(
        "chat.html",
        {"request": request}
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(
    chat_request: ChatRequest,
    engine: DialogueEngine = Depends(get_dialogue_engine)
):
    """
    Эндпоинт для отправки сообщений в чат.
    
    Args:
        chat_request: Запрос с историей диалога
        engine: Диалоговый движок
        
    Returns:
        Ответ ассистента с возможными предложениями
    """
    try:
        # Генерируем session_id если его нет
        session_id = chat_request.session_id or str(uuid.uuid4())
        
        # Обрабатываем сообщение
        result = await engine.process_user_message(chat_request.conversation)
        
        # Сохраняем историю
        save_chat_session(session_id, chat_request.conversation)
        
        return ChatResponse(
            assistant_reply=result["assistant_reply"],
            session_id=session_id,
            suggestions=result.get("suggestions")
        )
        
    except Exception as e:
        print(f"Ошибка в /api/chat: {e}")
        raise HTTPException(status_code=500, detail="Ошибка обработки запроса")


@app.post("/api/book")
async def book_appointment(booking: BookingRequest):
    """
    Эндпоинт для записи к врачу.
    
    Args:
        booking: Данные для записи
        
    Returns:
        Информация о созданной записи
    """
    try:
        appointment = doctor_tools.book_slot(
            slot_id=booking.slot_id,
            patient_name=booking.patient_name,
            symptoms_summary=booking.symptoms_summary
        )
        
        if not appointment:
            raise HTTPException(status_code=400, detail="Слот уже занят")
        
        return JSONResponse(
            content={
                "success": True,
                "appointment_id": appointment.appointment_id,
                "message": "Запись успешно создана"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Ошибка в /api/book: {e}")
        raise HTTPException(status_code=500, detail="Ошибка создания записи")


@app.get("/api/specialties")
async def get_specialties():
    """
    Получить список всех специализаций.
    
    Returns:
        Список специализаций
    """
    try:
        specialties = doctor_tools.get_specialties()
        return {"specialties": specialties}
    except Exception as e:
        print(f"Ошибка в /api/specialties: {e}")
        raise HTTPException(status_code=500, detail="Ошибка получения списка специализаций")


@app.get("/health")
async def health_check():
    """Проверка здоровья сервиса."""
    return {"status": "ok", "service": "medical-chat-assistant"}