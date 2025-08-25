# Telegram Analytics Bot

🤖 Кастомный Python-бот для аналитики Telegram-каналов с AI-рекомендациями и автоматическими отчетами.

## 🚀 Возможности

- **📊 Аналитика каналов**: Просмотры, реакции, репосты, Engagement Rate
- **📈 Тренды и графики**: Визуализация роста и трендов
- **🤖 AI-анализ**: Автоматические рекомендации и тематический анализ
- **📋 Отчеты**: Генерация отчетов в текстовом, HTML и PDF форматах
- **🔄 Автоматизация**: Планировщик задач для регулярного обновления данных
- **🌐 REST API**: Полноценное API для интеграции с внешними системами
- **📱 Telegram Bot**: Удобный интерфейс через Telegram

## 📋 Требования

- Python 3.10+
- PostgreSQL (рекомендуется) или SQLite
- Telegram API credentials
- OpenAI API key (для AI-аналитики)

## 🛠 Установка

### 1. Клонирование репозитория

```bash
git clone <repository-url>
cd telegram_analytics
```

### 2. Создание виртуального окружения

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate     # Windows
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Настройка конфигурации

Скопируйте файл конфигурации:
```bash
cp env.example .env
```

Отредактируйте `.env` файл:
```env
# Telegram API credentials
API_ID=your_api_id_here
API_HASH=your_api_hash_here

# OpenAI API
OPENAI_API_KEY=sk-your_openai_api_key_here

# Database
DATABASE_URL=postgresql+psycopg2://user:password@localhost/telegram_analytics
# Для SQLite: DATABASE_URL=sqlite:///./telegram_analytics.db

# Bot settings
BOT_TOKEN=your_bot_token_here
ADMIN_USER_ID=your_telegram_user_id

# Logging
LOG_LEVEL=INFO

# Analytics settings
DEFAULT_POSTS_LIMIT=100
DEFAULT_DAYS_BACK=30
FLOOD_WAIT_DELAY=0.5
```

### 5. Получение Telegram API credentials

1. Перейдите на https://my.telegram.org/
2. Войдите в свой аккаунт
3. Перейдите в "API development tools"
4. Создайте новое приложение
5. Скопируйте `api_id` и `api_hash`

### 6. Создание Telegram бота

1. Найдите @BotFather в Telegram
2. Отправьте команду `/newbot`
3. Следуйте инструкциям для создания бота
4. Скопируйте полученный токен

### 7. Настройка базы данных

#### PostgreSQL (рекомендуется)
```sql
CREATE DATABASE telegram_analytics;
CREATE USER telegram_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE telegram_analytics TO telegram_user;
```

#### SQLite (для разработки)
База данных будет создана автоматически при первом запуске.

## 🚀 Запуск

### Полный запуск (все компоненты)

```bash
python main.py
```

### Отдельные компоненты

#### Только Telegram бот
```bash
python bot.py
```

#### Только API сервер
```bash
python api.py
```

#### Только планировщик
```bash
python scheduler.py
```

## 📱 Использование бота

### Основные команды

- `/start` - Начать работу с ботом
- `/help` - Показать справку
- `/add_channel <username>` - Добавить канал для отслеживания
- `/stats <username>` - Получить статистику канала
- `/report <username>` - Сгенерировать полный отчет
- `/update <username>` - Обновить данные канала
- `/list` - Показать список отслеживаемых каналов

### Примеры использования

```
/add_channel example_channel
/stats example_channel
/report example_channel
```

## 🌐 REST API

### Основные эндпоинты

- `GET /api/channels` - Список всех каналов
- `GET /api/channels/{username}` - Информация о канале
- `POST /api/channels` - Добавить новый канал
- `GET /api/channels/{username}/posts` - Посты канала
- `GET /api/channels/{username}/stats` - Статистика канала
- `GET /api/channels/{username}/analytics` - Полная аналитика с AI
- `GET /api/channels/{username}/report/html` - HTML отчет
- `GET /api/channels/{username}/report/pdf` - PDF отчет

### Примеры API запросов

```bash
# Получить список каналов
curl http://localhost:8000/api/channels

# Добавить канал
curl -X POST http://localhost:8000/api/channels \
  -H "Content-Type: application/json" \
  -d '{"username": "example_channel", "limit": 100, "days_back": 30}'

# Получить статистику
curl "http://localhost:8000/api/channels/example_channel/stats?subscribers_count=10000"

# Получить HTML отчет
curl "http://localhost:8000/api/channels/example_channel/report/html?subscribers_count=10000" \
  -o report.html
```

## 📊 Анализируемые метрики

### Основные метрики
- **Просмотры** - количество просмотров постов
- **Реакции** - количество реакций (лайки, дизлайки, эмодзи)
- **Репосты** - количество пересылок
- **Комментарии** - количество комментариев
- **Engagement Rate (ER)** - (реакции + комментарии + репосты) / подписчики * 100

### Дополнительные метрики
- **Тренды роста** - анализ динамики метрик
- **Лучшие посты** - топ постов по ER и просмотрам
- **Анализ контента** - типы медиа, ссылки, длина текста
- **AI-рекомендации** - автоматические советы по улучшению

## 🔧 Конфигурация

### Настройки парсера
- `DEFAULT_POSTS_LIMIT` - количество постов для анализа (по умолчанию: 100)
- `DEFAULT_DAYS_BACK` - период анализа в днях (по умолчанию: 30)
- `FLOOD_WAIT_DELAY` - задержка между запросами в секундах (по умолчанию: 0.5)

### Настройки планировщика
- Обновление данных каждые 6 часов
- Ежедневное обновление в 9:00
- Еженедельные отчеты по воскресеньям в 10:00
- Очистка старых данных 1-го числа каждого месяца

## 📁 Структура проекта

```
telegram_analytics/
├── main.py              # Главный файл приложения
├── config.py            # Конфигурация
├── database.py          # Работа с базой данных
├── parser.py            # Парсер Telegram
├── analytics.py         # Аналитика и метрики
├── report.py            # Генерация отчетов
├── bot.py              # Telegram бот
├── api.py              # REST API
├── scheduler.py        # Планировщик задач
├── requirements.txt    # Зависимости
├── env.example         # Пример конфигурации
├── README.md           # Документация
├── sessions/           # Файлы сессий Telegram
├── reports/            # Сгенерированные отчеты
└── logs/              # Логи приложения
```

## 🔒 Безопасность

### Рекомендации
- Храните `.env` файл в безопасном месте
- Не коммитьте секретные ключи в репозиторий
- Используйте прокси для обхода блокировок
- Регулярно обновляйте зависимости
- Настройте бэкапы базы данных

### Ограничения Telegram API
- Соблюдайте лимиты запросов (flood limits)
- Используйте задержки между запросами
- Обрабатывайте ошибки подключения
- Работайте только с публичными каналами

## 🐛 Устранение неполадок

### Частые проблемы

#### Ошибка подключения к Telegram
```
Error: Failed to connect to Telegram API
```
**Решение**: Проверьте правильность `API_ID` и `API_HASH`

#### Ошибка авторизации бота
```
Error: Bot token is invalid
```
**Решение**: Проверьте правильность `BOT_TOKEN`

#### Ошибка базы данных
```
Error: Database connection failed
```
**Решение**: Проверьте настройки `DATABASE_URL`

#### Flood wait error
```
FloodWaitError: A wait of X seconds is required
```
**Решение**: Увеличьте `FLOOD_WAIT_DELAY` в конфигурации

### Логирование

Логи сохраняются в папке `logs/`:
- `telegram_analytics.log` - основные логи приложения
- Уровень логирования настраивается через `LOG_LEVEL`

## 📈 Мониторинг

### Health Check
```bash
curl http://localhost:8000/health
```

### Статус планировщика
```python
from scheduler import scheduler
jobs = scheduler.get_job_status()
print(jobs)
```

## 🔄 Обновления

### Обновление зависимостей
```bash
pip install -r requirements.txt --upgrade
```

### Обновление базы данных
```bash
# Создание миграций (если используется Alembic)
alembic revision --autogenerate -m "Update description"
alembic upgrade head
```

## 🤝 Вклад в проект

1. Форкните репозиторий
2. Создайте ветку для новой функции
3. Внесите изменения
4. Добавьте тесты
5. Создайте Pull Request

## 📄 Лицензия

MIT License

## 📞 Поддержка

- Создайте Issue в GitHub
- Опишите проблему подробно
- Приложите логи и конфигурацию

## 🔮 Планы развития

- [ ] Веб-интерфейс для управления
- [ ] Интеграция с Google Sheets
- [ ] Сравнительный анализ каналов
- [ ] Экспорт в Excel/CSV
- [ ] Уведомления в Telegram
- [ ] Docker контейнеризация
- [ ] Масштабирование на несколько серверов
- [ ] Кэширование данных
- [ ] Анализ комментариев
- [ ] Определение лучшего времени публикации

---

**Примечание**: Этот бот предназначен для анализа публичных Telegram-каналов. Соблюдайте правила использования Telegram API и законодательство вашей страны.
