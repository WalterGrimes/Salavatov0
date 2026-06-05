document.addEventListener('DOMContentLoaded', () => {
    const taskForm = document.getElementById('task-form');
    const taskInput = document.getElementById('task-input');
    const charCounter = document.getElementById('char-counter');
    const errorMessage = document.getElementById('error-message');
    const errorText = document.getElementById('error-text');
    const tasksList = document.getElementById('tasks-list');
    const totalCountEl = document.getElementById('total-count');
    const completedCountEl = document.getElementById('completed-count');
    const filterButtons = document.querySelectorAll('.filter-btn');

    let allTasks = [];
    let currentFilter = 'all';

    // Счётчик символов
    taskInput.addEventListener('input', () => {
        const len = taskInput.value.length;
        charCounter.textContent = `${len}/100`;
        
        if (len > 100) {
            charCounter.classList.add('limit-reached');
        } else {
            charCounter.classList.remove('limit-reached');
        }
    });

    // Показать ошибку
    function showError(text) {
        errorText.textContent = text;
        errorMessage.classList.remove('hide');
        
        // Автоматически скрыть через 4 секунды
        setTimeout(() => {
            errorMessage.classList.add('hide');
        }, 4000);
    }

    // Загрузка задач
    async function loadTasks() {
        try {
            const response = await fetch('/api/tasks');
            if (!response.ok) throw new Error('Ошибка при загрузке задач');
            allTasks = await response.json();
            renderTasks();
        } catch (error) {
            console.error(error);
            tasksList.innerHTML = `<li class="error-placeholder">${error.message}</li>`;
        }
    }

    // Отрисовка списка задач с учётом фильтра
    function renderTasks() {
        tasksList.innerHTML = '';
        
        const filteredTasks = allTasks.filter(task => {
            if (currentFilter === 'active') return !task.completed;
            if (currentFilter === 'completed') return task.completed;
            return true;
        });

        // Обновление счётчиков
        totalCountEl.textContent = allTasks.length;
        completedCountEl.textContent = allTasks.filter(t => t.completed).length;

        if (filteredTasks.length === 0) {
            tasksList.innerHTML = `<li class="empty-placeholder">Задач пока нет</li>`;
            return;
        }

        filteredTasks.forEach(task => {
            const li = document.createElement('li');
            li.className = `task-item ${task.completed ? 'completed' : ''}`;
            li.dataset.id = task.id;

            li.innerHTML = `
                <label class="task-checkbox-wrapper">
                    <input type="checkbox" ${task.completed ? 'checked' : ''}>
                    <span class="custom-checkbox"></span>
                    <span class="task-title">${escapeHTML(task.title)}</span>
                </label>
                <button class="btn-delete" title="Удалить">&times;</button>
            `;

            // Слушатель для чекбокса
            const checkbox = li.querySelector('input[type="checkbox"]');
            checkbox.addEventListener('change', async (e) => {
                await toggleTaskStatus(task.id, e.target.checked);
            });

            // Слушатель для удаления
            const deleteBtn = li.querySelector('.btn-delete');
            deleteBtn.addEventListener('click', async () => {
                await deleteTask(task.id);
            });

            tasksList.appendChild(li);
        });
    }

    // Экранирование HTML во избежание XSS
    function escapeHTML(str) {
        return str.replace(/[&<>'"]/g, 
            tag => ({
                '&': '&amp;',
                '<': '&lt;',
                '>': '&gt;',
                "'": '&#39;',
                '"': '&quot;'
            }[tag] || tag)
        );
    }

    // Добавление задачи
    taskForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const title = taskInput.value.trim();

        try {
            const response = await fetch('/api/tasks', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ title })
            });

            const result = await response.json();

            if (!response.ok) {
                showError(result.error || 'Произошла ошибка при сохранении');
                return;
            }

            // Успех
            taskInput.value = '';
            charCounter.textContent = '0/100';
            charCounter.classList.remove('limit-reached');
            await loadTasks();
        } catch (error) {
            showError('Сбой подключения к серверу.');
            console.error(error);
        }
    });

    // Изменение статуса задачи
    async function toggleTaskStatus(id, completed) {
        try {
            const response = await fetch(`/api/tasks/${id}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ completed })
            });

            if (!response.ok) {
                const err = await response.json();
                showError(err.error || 'Не удалось обновить статус');
                await loadTasks(); // Откат состояния
                return;
            }

            // Обновим локальный статус без перезагрузки всех задач
            const task = allTasks.find(t => t.id === id);
            if (task) {
                task.completed = completed;
                renderTasks();
            }
        } catch (error) {
            showError('Ошибка сети при обновлении задачи.');
            console.error(error);
            await loadTasks();
        }
    }

    // Удаление задачи
    async function deleteTask(id) {
        try {
            const response = await fetch(`/api/tasks/${id}`, {
                method: 'DELETE'
            });

            if (!response.ok) {
                const err = await response.json();
                showError(err.error || 'Не удалось удалить задачу');
                return;
            }

            // Удалим локально и перерисуем
            allTasks = allTasks.filter(t => t.id !== id);
            renderTasks();
        } catch (error) {
            showError('Ошибка сети при удалении задачи.');
            console.error(error);
        }
    }

    // Управление фильтрами
    filterButtons.forEach(btn => {
        btn.addEventListener('click', (e) => {
            filterButtons.forEach(b => b.classList.remove('active'));
            e.target.classList.add('active');
            currentFilter = e.target.dataset.filter;
            renderTasks();
        });
    });

    // Инициализация
    loadTasks();
});
