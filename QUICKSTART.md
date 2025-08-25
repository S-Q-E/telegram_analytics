# 🚀 Быстрый старт - Telegram Analytics Bot

## ⚡ Быстрая установка (5 минут)

### 1. Установка зависимостей
```bash
pip install -r requirements.txt
```

### 2. Настройка конфигурации
```bash
# Скопируйте файл конфигурации
cp env.example .env

# Отредактируйте .env файл
# Добавьте ваши API ключи:
# - API_ID и API_HASH (получите на https://my.telegram.org/)
# - BOT_TOKEN (получите у @BotFather)
# - OPENAI_API_KEY (опционально, для AI-аналитики)
```

### 3. Тестирование установки
```bash
python test_setup.py
```

### 4. Запуск системы
```bash
python main.py
```

## 📱 Использование бота

1. Найдите вашего бота в Telegram
2. Отправьте `/start`
3. Добавьте канал: `/add_channel example_channel`
4. Получите статистику: `/stats example_channel`
5. Сгенерируйте отчет: `/report example_channel`

## 🌐 API доступ

- **Документация**: http://localhost:8000/docs
- **API**: http://localhost:8000/api
- **Health check**: http://localhost:8000/health

## 🔧 Основные команды

### Запуск компонентов отдельно:
```bash
# Только бот
python bot.py

# Только API
python api.py

# Только планировщик
python scheduler.py
```

### Тестирование:
```bash
# Полное тестирование
python test_setup.py

# Тест парсера
python -c "import asyncio; from parser import TelegramParser; asyncio.run(TelegramParser().connect())"
```

## ⚠️ Важные замечания

1. **API ключи**: Обязательно настройте Telegram API credentials
2. **База данных**: По умолчанию используется SQLite, для продакшена - PostgreSQL
3. **Прокси**: При необходимости настройте PROXY_URL в .env
4. **Логи**: Проверяйте папку `logs/` для диагностики проблем

## 🆘 Если что-то не работает

1. Проверьте логи в `logs/telegram_analytics.log`
2. Запустите `python test_setup.py` для диагностики
3. Убедитесь, что все API ключи настроены правильно
4. Проверьте подключение к интернету

## 📞 Поддержка

- Подробная документация: `README.md`
- Тестовый скрипт: `python test_setup.py`
- Логи: `logs/telegram_analytics.log`

---

**Готово!** 🎉 Ваш Telegram Analytics Bot запущен и готов к работе!
