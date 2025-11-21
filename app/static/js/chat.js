/**
 * Клиентская логика чата
 */

// Глобальные переменные
let conversation = [];
let sessionId = null;
let currentSuggestions = null;

// DOM элементы
const chatMessages = document.getElementById('chatMessages');
const userInput = document.getElementById('userInput');
const sendButton = document.getElementById('sendButton');
const loadingIndicator = document.getElementById('loadingIndicator');
const suggestionsArea = document.getElementById('suggestionsArea');
const suggestionsList = document.getElementById('suggestionsList');
const bookingModal = document.getElementById('bookingModal');
const closeModal = document.getElementById('closeModal');
const confirmBooking = document.getElementById('confirmBooking');

// Данные для записи
let selectedSlotId = null;
let selectedDoctorName = null;
let selectedSlotTime = null;

// Обработчики событий
sendButton.addEventListener('click', sendMessage);
userInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

closeModal.addEventListener('click', closeBookingModal);
confirmBooking.addEventListener('click', confirmBookingAction);

// Закрытие модального окна при клике вне его
window.addEventListener('click', (e) => {
    if (e.target === bookingModal) {
        closeBookingModal();
    }
});

/**
 * Отправка сообщения
 */
async function sendMessage() {
    const messageText = userInput.value.trim();

    if (!messageText) {
        return;
    }

    // Добавляем сообщение пользователя в UI
    addMessageToUI('user', messageText);

    // Добавляем в историю
    conversation.push({
        role: 'user',
        content: messageText
    });

    // Очищаем поле ввода
    userInput.value = '';

    // Показываем индикатор загрузки
    showLoading();
    disableInput();

    try {
        // Отправляем запрос на сервер
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                conversation: conversation,
                session_id: sessionId
            })
        });

        if (!response.ok) {
            throw new Error('Ошибка сервера');
        }

        const data = await response.json();

        // Сохраняем session_id
        sessionId = data.session_id;

        // Добавляем ответ ассистента
        conversation.push({
            role: 'assistant',
            content: data.assistant_reply
        });

        addMessageToUI('assistant', data.assistant_reply);

        // Показываем предложения если есть
        if (data.suggestions && data.suggestions.length > 0) {
            currentSuggestions = data.suggestions;
            showSuggestions(data.suggestions);
        } else {
            hideSuggestions();
        }

    } catch (error) {
        console.error('Ошибка:', error);
        addMessageToUI('assistant', 'Извините, произошла ошибка. Попробуйте еще раз.');
    } finally {
        hideLoading();
        enableInput();
        userInput.focus();
    }
}

/**
 * Добавление сообщения в UI
 */
function addMessageToUI(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}-message`;

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';

    if (role === 'assistant') {
        contentDiv.innerHTML = `<strong>Ассистент:</strong><br>${escapeHtml(content)}`;
    } else {
        contentDiv.textContent = content;
    }

    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);

    // Прокрутка вниз
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

/**
 * Показать предложения по записи
 */
function showSuggestions(suggestions) {
    suggestionsList.innerHTML = '';

    suggestions.forEach(suggestion => {
        const card = document.createElement('div');
        card.className = 'suggestion-card';

        card.innerHTML = `
            <h4>${escapeHtml(suggestion.doctor_name)}</h4>
            <p><strong>Специализация:</strong> ${escapeHtml(suggestion.specialty)}</p>
            <p><strong>Кабинет:</strong> ${escapeHtml(suggestion.room)}</p>
            <p><strong>Доступное время:</strong></p>
        `;

        suggestion.slots.forEach(slot => {
            const button = document.createElement('button');
            button.className = 'slot-button';
            button.textContent = slot.datetime;
            button.onclick = () => openBookingModal(
                slot.slot_id,
                suggestion.doctor_name,
                slot.datetime
            );
            card.appendChild(button);
        });

        suggestionsList.appendChild(card);
    });

    suggestionsArea.style.display = 'block';
}

/**
 * Скрыть предложения
 */
function hideSuggestions() {
    suggestionsArea.style.display = 'none';
    currentSuggestions = null;
}

/**
 * Открыть модальное окно записи
 */
function openBookingModal(slotId, doctorName, slotTime) {
    selectedSlotId = slotId;
    selectedDoctorName = doctorName;
    selectedSlotTime = slotTime;

    document.getElementById('modalDoctorName').textContent = doctorName;
    document.getElementById('modalSlotTime').textContent = slotTime;
    document.getElementById('patientName').value = '';
    document.getElementById('patientSymptoms').value = '';

    bookingModal.style.display = 'flex';
}

/**
 * Закрыть модальное окно
 */
function closeBookingModal() {
    bookingModal.style.display = 'none';
}

/**
 * Подтверждение записи
 */
async function confirmBookingAction() {
    const patientName = document.getElementById('patientName').value.trim();
    const patientSymptoms = document.getElementById('patientSymptoms').value.trim();

    if (!patientName || !patientSymptoms) {
        alert('Пожалуйста, заполните все поля');
        return;
    }

    try {
        const response = await fetch('/api/book', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                slot_id: selectedSlotId,
                patient_name: patientName,
                symptoms_summary: patientSymptoms,
                session_id: sessionId
            })
        });

        if (!response.ok) {
            throw new Error('Не удалось создать запись');
        }

        const data = await response.json();

        // Закрываем модальное окно
        closeBookingModal();

        // Показываем сообщение об успехе
        addMessageToUI('assistant',
            `✓ Запись успешно создана!\n\nВрач: ${selectedDoctorName}\nВремя: ${selectedSlotTime}\n\nНомер записи: ${data.appointment_id}\n\nПожалуйста, приходите за 10 минут до приема.`
        );

        // Скрываем предложения
        hideSuggestions();

    } catch (error) {
        console.error('Ошибка записи:', error);
        alert('Ошибка при создании записи. Попробуйте еще раз.');
    }
}

/**
 * Показать индикатор загрузки
 */
function showLoading() {
    loadingIndicator.style.display = 'flex';
}

/**
 * Скрыть индикатор загрузки
 */
function hideLoading() {
    loadingIndicator.style.display = 'none';
}

/**
 * Отключить ввод
 */
function disableInput() {
    userInput.disabled = true;
    sendButton.disabled = true;
}

/**
 * Включить ввод
 */
function enableInput() {
    userInput.disabled = false;
    sendButton.disabled = false;
}

/**
 * Экранирование HTML
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML.replace(/\n/g, '<br>');
}