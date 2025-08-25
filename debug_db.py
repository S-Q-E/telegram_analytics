#!/usr/bin/env python3
"""
Скрипт для диагностики базы данных Telegram Analytics
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import db_manager
from config import Config
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def debug_database():
    """Диагностика базы данных"""
    print("🔍 Диагностика базы данных Telegram Analytics")
    print("=" * 50)
    
    try:
        # Проверяем подключение к базе
        print(f"📊 База данных: {Config.DATABASE_URL}")
        
        # Получаем все каналы
        channels = db_manager.get_all_channels()
        print(f"\n📋 Найдено каналов: {len(channels)}")
        
        for i, channel in enumerate(channels, 1):
            print(f"\n{i}. Канал: @{channel.username}")
            print(f"   ID: {channel.id}")
            print(f"   Channel ID: {channel.channel_id}")
            print(f"   Название: {channel.title}")
            print(f"   Подписчиков: {channel.subscribers_count:,}")
            print(f"   Активен: {channel.is_active}")
            print(f"   Создан: {channel.created_at}")
            print(f"   Обновлен: {channel.updated_at}")
            
            # Проверяем посты
            posts = db_manager.get_channel_posts(channel.id, limit=10)
            print(f"   📝 Постов в базе: {len(posts)}")
            
            if posts:
                print("   Последние посты:")
                for j, post in enumerate(posts[:3], 1):
                    print(f"     {j}. ID: {post.message_id}, Просмотры: {post.views}, Дата: {post.date}")
            
            # Проверяем через get_channel_by_username
            channel_by_username = db_manager.get_channel_by_username(channel.username)
            if channel_by_username:
                print(f"   ✅ Найден через get_channel_by_username")
                print(f"   📊 Постов через relationship: {len(channel_by_username.posts)}")
            else:
                print(f"   ❌ НЕ найден через get_channel_by_username")
        
        # Тестируем analytics
        print("\n" + "=" * 50)
        print("🧮 Тестирование аналитики")
        
        if channels:
            test_channel = channels[0]
            print(f"Тестируем канал: @{test_channel.username}")
            
            from analytics import TelegramAnalytics
            analytics = TelegramAnalytics()
            
            # Загружаем данные
            success = analytics.load_channel_data(test_channel.username)
            print(f"Загрузка данных: {'✅' if success else '❌'}")
            
            if success and analytics.df is not None:
                print(f"DataFrame размер: {analytics.df.shape}")
                print(f"Колонки: {list(analytics.df.columns)}")
                
                if not analytics.df.empty:
                    # Тестируем метрики
                    metrics = analytics.get_basic_metrics(test_channel.subscribers_count or 1000)
                    print(f"Метрики: {metrics}")
                else:
                    print("DataFrame пустой")
            else:
                print("Не удалось загрузить данные")
        
    except Exception as e:
        print(f"❌ Ошибка при диагностике: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_database()

