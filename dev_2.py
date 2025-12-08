"""
Модуль кеширования с уязвимостью инвалидации кеша
Версия, которую обсуждают в code review
"""

import redis
import json
import pickle
import hashlib
from typing import Any, Optional, Dict, List
from functools import wraps
import time

class CacheManager:
    def __init__(self, host: str = 'localhost', port: int = 6379):
        self.redis = redis.Redis(host=host, port=port, decode_responses=True)
        
    def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Получение пользователя по ID с кешированием на 5 минут"""
        cache_key = f"user:{user_id}"
        
        # Попытка получить из кеша
        cached_data = self.redis.get(cache_key)
        if cached_data:
            return json.loads(cached_data)
        
        # Если нет в кеше — загружаем из БД (симуляция)
        user_data = self._load_user_from_db(user_id)
        if user_data:
            # Кешируем на 5 минут
            self.redis.setex(cache_key, 300, json.dumps(user_data))
        
        return user_data
    
    def update_user(self, user_id: int, updates: Dict[str, Any]) -> bool:
        """Обновление пользователя"""
        # Обновляем в БД (симуляция)
        success = self._update_user_in_db(user_id, updates)
        
        if success:
            # Удаляем кеш этого пользователя (ПРОБЛЕМА: только этот кеш!)
            self.redis.delete(f"user:{user_id}")
            # НЕ удаляем кеши списков пользователей, где есть этот user!
            # НЕ удаляем кеш друзей пользователя!
        
        return success
    
    def get_user_friends(self, user_id: int) -> List[Dict[str, Any]]:
        """Получение списка друзей пользователя с кешированием на 30 секунд"""
        cache_key = f"user_friends:{user_id}"
        
        cached_data = self.redis.get(cache_key)
        if cached_data:
            return pickle.loads(cached_data)
        
        # Загрузка из БД (симуляция)
        friends = self._load_friends_from_db(user_id)
        
        # Кешируем на 30 секунд
        self.redis.setex(cache_key, 30, pickle.dumps(friends))
        
        return friends
    
    def get_users_list(self, page: int = 1, per_page: int = 20) -> List[Dict[str, Any]]:
        """Получение списка пользователей (в диалоге сказано, что не кешируется)"""
        # В коде ниже показано, как это МОГЛО бы выглядеть, если бы кешировалось
        cache_key = f"users_list:page:{page}:per_page:{per_page}"
        
        # Этот метод в проде не кешируется (по словам разработчика в диалоге)
        # Но если бы кешировался — была бы проблема:
        # При обновлении любого пользователя, этот кеш не инвалидируется!
        
        return self._load_users_list_from_db(page, per_page)
    
    def get_mutual_friends(self, user1_id: int, user2_id: int) -> List[Dict[str, Any]]:
        """Получение общих друзей двух пользователей"""
        cache_key = f"mutual_friends:{user1_id}:{user2_id}"
        
        cached_data = self.redis.get(cache_key)
        if cached_data:
            return pickle.loads(cached_data)
        
        mutual_friends = self._find_mutual_friends_in_db(user1_id, user2_id)
        
        # Кешируем на 60 секунд
        self.redis.setex(cache_key, 60, pickle.dumps(mutual_friends))
        
        return mutual_friends
    
    def get_suggested_users(self, user_id: int) -> List[Dict[str, Any]]:
        """Получение рекомендованных пользователей"""
        cache_key = f"suggested_users:{user_id}"
        
        cached_data = self.redis.get(cache_key)
        if cached_data:
            return pickle.loads(cached_data)
        
        suggested = self._find_suggested_users_in_db(user_id)
        
        # Кешируем на 120 секунд
        self.redis.setex(cache_key, 120, pickle.dumps(suggested))
        
        return suggested
    
    # ПРОБЛЕМА: Нет механизма инвалидации связанных кешей!
    # При обновлении пользователя нужно инвалидировать:
    # 1. Кеш самого пользователя ✓ (делается в update_user)
    # 2. Кеш списков пользователей, где он есть ✗ (НЕ делается)
    # 3. Кеш друзей пользователя ✗ (НЕ делается)
    # 4. Кеш общих друзей с ним ✗ (НЕ делается)
    # 5. Кеш рекомендованных пользователей для него ✗ (НЕ делается)
    
    # Симуляционные методы для БД
    def _load_user_from_db(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Симуляция загрузки пользователя из БД"""
        # В реальности здесь был бы запрос к БД
        time.sleep(0.1)  # Симуляция медленного запроса
        return {
            "id": user_id,
            "name": f"User {user_id}",
            "email": f"user{user_id}@example.com",
            "updated_at": time.time()
        }
    
    def _update_user_in_db(self, user_id: int, updates: Dict[str, Any]) -> bool:
        """Симуляция обновления пользователя в БД"""
        time.sleep(0.05)
        return True
    
    def _load_friends_from_db(self, user_id: int) -> List[Dict[str, Any]]:
        """Симуляция загрузки друзей из БД"""
        time.sleep(0.2)
        return [{"id": i, "name": f"Friend {i}"} for i in range(1, 6)]
    
    def _load_users_list_from_db(self, page: int, per_page: int) -> List[Dict[str, Any]]:
        """Симуляция загрузки списка пользователей"""
        time.sleep(0.15)
        return [{"id": i, "name": f"User {i}"} for i in range(per_page)]
    
    def _find_mutual_friends_in_db(self, user1_id: int, user2_id: int) -> List[Dict[str, Any]]:
        """Симуляция поиска общих друзей"""
        time.sleep(0.25)
        return [{"id": i, "name": f"Mutual Friend {i}"} for i in range(1, 4)]
    
    def _find_suggested_users_in_db(self, user_id: int) -> List[Dict[str, Any]]:
        """Симуляция поиска рекомендованных пользователей"""
        time.sleep(0.3)
        return [{"id": i, "name": f"Suggested User {i}"} for i in range(10, 15)]


# Пример использования, показывающий проблему
if __name__ == "__main__":
    cache = CacheManager()
    
    print("=== Демонстрация проблемы с инвалидацией кеша ===")
    
    # 1. Получаем пользователя 1 (кешируется)
    print("\n1. Получаем пользователя 1 (кеш создается):")
    user1 = cache.get_user(1)
    print(f"   Пользователь: {user1['name']}")
    
    # 2. Получаем друзей пользователя 1 (кешируется)
    print("\n2. Получаем друзей пользователя 1 (кеш создается):")
    friends = cache.get_user_friends(1)
    print(f"   Друзей: {len(friends)}")
    
    # 3. Обновляем пользователя 1
    print("\n3. Обновляем пользователя 1:")
    cache.update_user(1, {"name": "Updated User 1"})
    print("   Пользователь обновлен, кеш user:1 удален")
    
    # 4. Снова получаем пользователя 1 (кеш инвалидирован, загружается заново)
    print("\n4. Снова получаем пользователя 1:")
    user1_updated = cache.get_user(1)
    print(f"   Пользователь (должен быть обновленным): {user1_updated['name']}")
    
    # 5. Снова получаем друзей пользователя 1 (ПРОБЛЕМА: кеш НЕ инвалидирован!)
    print("\n5. Снова получаем друзей пользователя 1:")
    print("   ПРОБЛЕМА: кеш user_friends:1 НЕ был инвалидирован при обновлении пользователя!")
    print("   Хотя данные о друзьях могут зависеть от обновленных данных пользователя")
    
    # 6. Получаем список пользователей (если бы кешировался)
    print("\n6. Если бы users_list кешировался:")
    print("   ПРОБЛЕМА: кеш списка пользователей тоже НЕ инвалидируется")
    print("   В списке могли бы быть старые данные обновленного пользователя")