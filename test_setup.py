#!/usr/bin/env python3
"""
Тестовый скрипт для проверки установки и базовой функциональности
Telegram Analytics Bot
"""

import sys
import os
import asyncio
import logging
from datetime import datetime

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_imports():
    """Тестирование импорта модулей"""
    logger.info("🔍 Тестирование импорта модулей...")
    
    try:
        import config
        logger.info("✅ config.py - OK")
    except Exception as e:
        logger.error(f"❌ config.py - Ошибка: {e}")
        return False
    
    try:
        import database
        logger.info("✅ database.py - OK")
    except Exception as e:
        logger.error(f"❌ database.py - Ошибка: {e}")
        return False
    
    try:
        import parser
        logger.info("✅ parser.py - OK")
    except Exception as e:
        logger.error(f"❌ parser.py - Ошибка: {e}")
        return False
    
    try:
        import analytics
        logger.info("✅ analytics.py - OK")
    except Exception as e:
        logger.error(f"❌ analytics.py - Ошибка: {e}")
        return False
    
    try:
        import report
        logger.info("✅ report.py - OK")
    except Exception as e:
        logger.error(f"❌ report.py - Ошибка: {e}")
        return False
    
    try:
        import bot
        logger.info("✅ bot.py - OK")
    except Exception as e:
        logger.error(f"❌ bot.py - Ошибка: {e}")
        return False
    
    try:
        import api
        logger.info("✅ api.py - OK")
    except Exception as e:
        logger.error(f"❌ api.py - Ошибка: {e}")
        return False
    
    try:
        import scheduler
        logger.info("✅ scheduler.py - OK")
    except Exception as e:
        logger.error(f"❌ scheduler.py - Ошибка: {e}")
        return False
    
    return True

def test_config():
    """Тестирование конфигурации"""
    logger.info("🔍 Тестирование конфигурации...")
    
    try:
        from config import Config
        
        # Проверка обязательных переменных
        required_vars = ['API_ID', 'API_HASH', 'BOT_TOKEN']
        missing_vars = []
        
        for var in required_vars:
            value = getattr(Config, var, None)
            if not value:
                missing_vars.append(var)
        
        if missing_vars:
            logger.warning(f"⚠️ Отсутствуют переменные окружения: {missing_vars}")
            logger.warning("Создайте файл .env на основе env.example")
            return False
        else:
            logger.info("✅ Конфигурация - OK")
            return True
            
    except Exception as e:
        logger.error(f"❌ Ошибка конфигурации: {e}")
        return False

def test_database():
    """Тестирование базы данных"""
    logger.info("🔍 Тестирование базы данных...")
    
    try:
        from database import db_manager
        
        # Создание таблиц
        db_manager.create_tables()
        logger.info("✅ База данных - OK")
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка базы данных: {e}")
        return False

def test_directories():
    """Тестирование создания директорий"""
    logger.info("🔍 Тестирование директорий...")
    
    try:
        from config import Config
        
        directories = [Config.SESSIONS_DIR, Config.REPORTS_DIR, Config.LOGS_DIR]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            if os.path.exists(directory):
                logger.info(f"✅ Директория {directory} - OK")
            else:
                logger.error(f"❌ Не удалось создать директорию {directory}")
                return False
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка создания директорий: {e}")
        return False

async def test_telegram_connection():
    """Тестирование подключения к Telegram"""
    logger.info("🔍 Тестирование подключения к Telegram...")
    
    try:
        from config import Config
        from parser import TelegramParser
        
        if not Config.API_ID or not Config.API_HASH:
            logger.warning("⚠️ API_ID или API_HASH не настроены")
            return False
        
        # Попытка подключения
        async with TelegramParser() as parser:
            logger.info("✅ Подключение к Telegram - OK")
            return True
            
    except Exception as e:
        logger.error(f"❌ Ошибка подключения к Telegram: {e}")
        return False

def test_dependencies():
    """Тестирование зависимостей"""
    logger.info("🔍 Тестирование зависимостей...")
    
    required_packages = [
        'telethon',
        'pandas',
        'matplotlib',
        'plotly',
        'openai',
        'fastapi',
        'sqlalchemy',
        'apscheduler',
        'aiogram',
        'reportlab',
        'uvicorn'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            logger.info(f"✅ {package} - OK")
        except ImportError:
            missing_packages.append(package)
            logger.error(f"❌ {package} - НЕ УСТАНОВЛЕН")
    
    if missing_packages:
        logger.error(f"❌ Отсутствуют пакеты: {missing_packages}")
        logger.error("Установите их командой: pip install -r requirements.txt")
        return False
    
    return True

def generate_test_report():
    """Генерация тестового отчета"""
    logger.info("🔍 Генерация тестового отчета...")
    
    try:
        from report import ReportGenerator
        
        generator = ReportGenerator()
        
        # Создание тестового отчета
        test_report = f"""
📊 ТЕСТОВЫЙ ОТЧЕТ
{'='*50}

Дата: {datetime.now().strftime('%Y-%m-%d %H:%M')}
Статус: УСТАНОВКА ЗАВЕРШЕНА

📋 ПРОВЕРЕННЫЕ КОМПОНЕНТЫ:
✅ Импорт модулей
✅ Конфигурация
✅ База данных
✅ Директории
✅ Зависимости

🚀 ГОТОВ К РАБОТЕ!

Для запуска используйте:
python main.py

{'='*50}
"""
        
        # Сохранение отчета
        report_path = "reports/test_setup_report.txt"
        os.makedirs("reports", exist_ok=True)
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(test_report)
        
        logger.info(f"✅ Тестовый отчет сохранен: {report_path}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка генерации отчета: {e}")
        return False

async def main():
    """Основная функция тестирования"""
    logger.info("🚀 Запуск тестирования Telegram Analytics Bot")
    logger.info("=" * 60)
    
    tests = [
        ("Зависимости", test_dependencies),
        ("Импорты", test_imports),
        ("Конфигурация", test_config),
        ("Директории", test_directories),
        ("База данных", test_database),
        ("Telegram подключение", test_telegram_connection),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"\n📋 Тест: {test_name}")
        logger.info("-" * 40)
        
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            
            if result:
                passed += 1
                logger.info(f"✅ {test_name} - ПРОЙДЕН")
            else:
                logger.error(f"❌ {test_name} - ПРОВАЛЕН")
                
        except Exception as e:
            logger.error(f"❌ {test_name} - ОШИБКА: {e}")
    
    # Генерация финального отчета
    logger.info(f"\n📊 РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ")
    logger.info("=" * 60)
    logger.info(f"Пройдено: {passed}/{total}")
    logger.info(f"Процент успеха: {(passed/total)*100:.1f}%")
    
    if passed == total:
        logger.info("🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ! Система готова к работе.")
        generate_test_report()
        
        logger.info("\n🚀 СЛЕДУЮЩИЕ ШАГИ:")
        logger.info("1. Настройте .env файл с вашими API ключами")
        logger.info("2. Запустите систему: python main.py")
        logger.info("3. Откройте бота в Telegram")
        logger.info("4. Используйте команду /start для начала работы")
        
    else:
        logger.error("❌ НЕКОТОРЫЕ ТЕСТЫ ПРОВАЛЕНЫ!")
        logger.error("Исправьте ошибки и запустите тест снова.")
        sys.exit(1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n⚠️ Тестирование прервано пользователем")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        sys.exit(1)
