import os
import json
from flask import Flask, jsonify, request, render_template

app = Flask(__name__)

DB_FILE = os.path.join(os.path.dirname(__file__), 'tasks.json')

def load_tasks():
    if not os.path.exists(DB_FILE):
        return []
    try:
        with open(DB_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []

def save_tasks(tasks):
    try:
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(tasks, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"Error saving tasks: {e}")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    return jsonify(load_tasks())

@app.route('/api/tasks', methods=['POST'])
def create_task():
    data = request.get_json() or {}
    title = data.get('title')
    
    # Validation
    if title is None:
        return jsonify({'error': 'Поле "title" обязательно.'}), 400
    
    if not isinstance(title, str):
        return jsonify({'error': 'Поле "title" должно быть строкой.'}), 400
        
    title = title.strip()
    if len(title) == 0:
        return jsonify({'error': 'Текст задачи не может быть пустым.'}), 400
        
    if len(title) > 100:
        return jsonify({'error': 'Длина задачи не должна превышать 100 символов.'}), 400
        
    tasks = load_tasks()
    
    # Generate unique ID
    new_id = 1
    if tasks:
        new_id = max(t['id'] for t in tasks) + 1
        
    new_task = {
        'id': new_id,
        'title': title,
        'completed': False
    }
    tasks.append(new_task)
    save_tasks(tasks)
    
    return jsonify(new_task), 201

@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):
    data = request.get_json() or {}
    completed = data.get('completed')
    
    if completed is None or not isinstance(completed, bool):
        return jsonify({'error': 'Поле "completed" должно быть логического типа (true/false).'}), 400
        
    tasks = load_tasks()
    task = next((t for t in tasks if t['id'] == task_id), None)
    
    if not task:
        return jsonify({'error': 'Задача не найдена.'}), 404
        
    task['completed'] = completed
    save_tasks(tasks)
    
    return jsonify(task)

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    tasks = load_tasks()
    task = next((t for t in tasks if t['id'] == task_id), None)
    
    if not task:
        return jsonify({'error': 'Задача не найдена.'}), 404
        
    tasks = [t for t in tasks if t['id'] != task_id]
    save_tasks(tasks)
    
    return jsonify({'message': 'Задача успешно удалена.'})

if __name__ == '__main__':
    # Initial data if empty
    if not os.path.exists(DB_FILE):
        save_tasks([
            {"id": 1, "title": "Изучить Flask и REST API", "completed": True},
            {"id": 2, "title": "Написать профессиональный тест-план", "completed": False},
            {"id": 3, "title": "Автоматизировать проверки на Python", "completed": False}
        ])
    app.run(debug=True, port=5000)
