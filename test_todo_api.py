import os
import json
import unittest
from app import app, DB_FILE

class TodoApiTestCase(unittest.TestCase):
    def setUp(self):
        # Переопределяем файл БД для тестов, чтобы не портить основные данные
        self.test_db = os.path.join(os.path.dirname(__file__), 'test_tasks.json')
        app.config['TESTING'] = True
        
        # Перехватываем файл БД в модуле app
        import app as app_module
        self.original_db = app_module.DB_FILE
        app_module.DB_FILE = self.test_db
        
        # Создаем пустую базу перед каждым тестом
        with open(self.test_db, 'w', encoding='utf-8') as f:
            json.dump([], f)
            
        self.client = app.test_client()

    def tearDown(self):
        # Восстанавливаем оригинальный путь и удаляем временный файл
        import app as app_module
        app_module.DB_FILE = self.original_db
        if os.path.exists(self.test_db):
            os.remove(self.test_db)

    def test_get_tasks_initially_empty(self):
        """Проверка GET /api/tasks: изначально список задач пуст"""
        response = self.client.get('/api/tasks')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.data.decode('utf-8')), [])

    def test_create_task_success(self):
        """Проверка POST /api/tasks: успешное добавление валидной задачи"""
        payload = {'title': 'Изучить автоматизацию тестирования'}
        response = self.client.post('/api/tasks', 
                                    data=json.dumps(payload),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['title'], 'Изучить автоматизацию тестирования')
        self.assertFalse(data['completed'])
        self.assertIn('id', data)

    def test_create_task_empty_title(self):
        """Проверка POST /api/tasks (Негативный): попытка отправить пустой текст задачи"""
        payload = {'title': '   '}
        response = self.client.post('/api/tasks', 
                                    data=json.dumps(payload),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data.decode('utf-8'))
        self.assertIn('error', data)
        self.assertEqual(data['error'], 'Текст задачи не может быть пустым.')

    def test_create_task_too_long_title(self):
        """Проверка POST /api/tasks (Негативный/Граничный): длина задачи более 100 символов"""
        long_title = 'A' * 101
        payload = {'title': long_title}
        response = self.client.post('/api/tasks', 
                                    data=json.dumps(payload),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data.decode('utf-8'))
        self.assertIn('error', data)
        self.assertEqual(data['error'], 'Длина задачи не должна превышать 100 символов.')

    def test_create_task_max_allowed_length(self):
        """Проверка POST /api/tasks (Граничный): максимальная разрешенная длина (100 символов)"""
        max_title = 'B' * 100
        payload = {'title': max_title}
        response = self.client.post('/api/tasks', 
                                    data=json.dumps(payload),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['title'], max_title)

    def test_update_task_status(self):
        """Проверка PUT /api/tasks/<id>: обновление статуса выполнения (выполнено)"""
        # Сначала создаем задачу
        payload = {'title': 'Тестовая задача для обновления'}
        create_resp = self.client.post('/api/tasks', 
                                       data=json.dumps(payload),
                                       content_type='application/json')
        task_id = json.loads(create_resp.data.decode('utf-8'))['id']
        
        # Обновляем статус на completed=True
        update_payload = {'completed': True}
        update_resp = self.client.put(f'/api/tasks/{task_id}',
                                      data=json.dumps(update_payload),
                                      content_type='application/json')
        self.assertEqual(update_resp.status_code, 200)
        data = json.loads(update_resp.data.decode('utf-8'))
        self.assertTrue(data['completed'])

    def test_delete_task(self):
        """Проверка DELETE /api/tasks/<id>: удаление существующей задачи"""
        # Сначала создаем задачу
        payload = {'title': 'Тестовая задача для удаления'}
        create_resp = self.client.post('/api/tasks', 
                                       data=json.dumps(payload),
                                       content_type='application/json')
        task_id = json.loads(create_resp.data.decode('utf-8'))['id']
        
        # Удаляем задачу
        delete_resp = self.client.delete(f'/api/tasks/{task_id}')
        self.assertEqual(delete_resp.status_code, 200)
        
        # Проверяем, что в списке пусто
        get_resp = self.client.get('/api/tasks')
        self.assertEqual(json.loads(get_resp.data.decode('utf-8')), [])

    def test_delete_nonexistent_task(self):
        """Проверка DELETE /api/tasks/<id> (Негативный): удаление несуществующей задачи"""
        response = self.client.delete('/api/tasks/999')
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data.decode('utf-8'))
        self.assertEqual(data['error'], 'Задача не найдена.')

if __name__ == '__main__':
    unittest.main()
