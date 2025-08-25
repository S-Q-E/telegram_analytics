import asyncio
import logging
from aiogram import Bot, Dispatcher, types, Router
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import os
from datetime import datetime

from config import Config
from database import db_manager
from parser import TelegramParser
from analytics import TelegramAnalytics
from report import ReportGenerator

# Configure logging
logging.basicConfig(level=getattr(logging, Config.LOG_LEVEL))
logger = logging.getLogger(__name__)

# Initialize bot and dispatcher
bot = Bot(token=Config.BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
router = Router()

# Initialize components
analytics = TelegramAnalytics()
report_generator = ReportGenerator()

@router.message(Command("start"))
async def cmd_start(message: types.Message):
    """Start command handler"""
    welcome_text = """
🤖 Добро пожаловать в Telegram Analytics Bot!

Этот бот поможет вам анализировать Telegram-каналы и получать подробную статистику.

📋 Доступные команды:
/add_channel <username> - добавить канал для отслеживания
/stats <username> - получить статистику канала
/report <username> - сгенерировать полный отчет
/help - показать справку

Примеры:
/add_channel example_channel
/stats example_channel
/report example_channel

⚠️ Примечание: Для анализа канала необходимо указать количество подписчиков вручную.
"""
    
    await message.answer(welcome_text)

@router.message(Command("help"))
async def cmd_help(message: types.Message):
    """Help command handler"""
    help_text = """
📖 Справка по использованию бота

🔹 Добавление канала:
/add_channel <username>
Пример: /add_channel example_channel

🔹 Получение статистики:
/stats <username>
Пример: /stats example_channel

🔹 Генерация отчета:
/report <username>
Пример: /report example_channel

📊 Что анализирует бот:
• Просмотры постов
• Реакции и комментарии
• Репосты
• Engagement Rate (ER)
• Тренды роста
• Лучшие посты
• AI-рекомендации

⚠️ Ограничения:
• Канал должен быть публичным
• Анализ доступен только для последних 30 дней
• Максимум 100 постов за раз

🔄 Обновление данных:
Данные обновляются автоматически при каждом запросе.
"""
    
    await message.answer(help_text)

@router.message(Command("add_channel"))
async def cmd_add_channel(message: types.Message):
    """Add channel command handler"""
    try:
        # Extract username from command
        args = message.text.split()
        if len(args) < 2:
            await message.answer("❌ Пожалуйста, укажите username канала.\nПример: /add_channel example_channel")
            return
        
        username = args[1].lstrip('@')
        
        # Check if user is admin
        if message.from_user.id != Config.ADMIN_USER_ID:
            await message.answer("❌ У вас нет прав для добавления каналов.")
            return
        
        await message.answer(f"🔄 Добавляю канал @{username}...")
        
        # Parse channel data
        async with TelegramParser() as parser:
            success = await parser.save_channel_data(username, limit=100, days_back=30)
            
            if success:
                channel = db_manager.get_channel_by_username(username)
                
                # Автоматический парсинг количества подписчиков
                try:
                    chat = await bot.get_chat(f'@{username}')
                    subscribers_count = chat.members_count
                    channel.subscribers_count = subscribers_count
                    with db_manager.get_session() as session:
                        session.commit()
                    await message.answer(f"👥 Подписчиков: {subscribers_count:,}")
                except Exception as e:
                    logger.error(f"Ошибка при получении подписчиков для @{username}: {e}")
                    await message.answer("⚠️ Не удалось получить количество подписчиков автоматически. Установлено по умолчанию: 0.")
                
                await message.answer(
                    f"✅ Канал @{username} успешно добавлен!\n"
                    f"📊 Загружено постов: {len(channel.posts) if channel else 0}\n"
                    f"📅 Период: последние 30 дней"
                )
            else:
                await message.answer(f"❌ Не удалось добавить канал @{username}.\nПроверьте правильность username и доступность канала.")
                
    except Exception as e:
        logger.error(f"Error in add_channel command: {e}")
        await message.answer("❌ Произошла ошибка при добавлении канала.")


from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# Определяем состояния FSM
class StatsState(StatesGroup):
    waiting_for_subscribers = State()

@router.message(Command("stats"))
async def cmd_stats(message: types.Message, state: FSMContext):
    """Stats command handler"""
    try:
        # Очищаем состояние перед началом, чтобы избежать зацикливания
        await state.clear()
        
        # Извлекаем username из команды
        args = message.text.split()
        if len(args) < 2:
            await message.answer("❌ Пожалуйста, укажите username канала.\nПример: /stats example_channel")
            return
        
        username = args[1].lstrip('@')
        
        await message.answer(f"📊 Анализирую канал @{username}...")
        
        # Получаем канал из базы данных
        channel = db_manager.get_channel_by_username(username)
        if not channel:
            await message.answer(f"❌ Канал @{username} не найден в базе данных.\nДобавьте его командой /add_channel {username}")
            return
        
        # Загружаем данные для анализа
        if not analytics.load_channel_data(username, days_back=30):
            await message.answer("❌ Не удалось загрузить данные для анализа.")
            return
        
        # Получаем subscribers_count из базы
        subscribers_count = channel.subscribers_count
        if subscribers_count <= 0:
            # Сохраняем username и команду в контексте FSM
            await state.update_data(username=username, command='stats')
            await state.set_state(StatsState.waiting_for_subscribers)
            await message.answer(
                f"📊 Для расчета метрик нужно указать количество подписчиков канала @{username} (не удалось получить автоматически).\n"
                f"Пожалуйста, отправьте число подписчиков (например: 10000)"
            )
            return
        
        # Рассчитываем метрики сразу
        metrics = analytics.get_basic_metrics(subscribers_count)
        if not metrics:
            await message.answer(f"❌ Не удалось получить статистику для канала @{username}. Проверьте данные постов.")
            return
        
        # Формируем и отправляем статистику
        stats_text = f"""
📊 Статистика канала @{username}
👥 Подписчиков: {subscribers_count:,}
📝 Всего постов: {metrics.get('total_posts', 0)}
👀 Средние просмотры: {metrics.get('avg_views', 0):.0f}
📈 Средний ER: {metrics.get('avg_engagement_rate', 0):.2f}%
👍 Всего реакций: {metrics.get('total_reactions', 0):,}
🔄 Всего репостов: {metrics.get('total_forwards', 0):,}
💬 Всего комментариев: {metrics.get('total_replies', 0):,}
🌟 Лучший пост (просмотры): {metrics.get('best_post_views', 0):,}
🚀 Лучший пост (ER): {metrics.get('best_post_engagement', 0):.2f}%
🎥 Постов с медиа: {metrics.get('posts_with_media', 0)}
🔗 Постов с ссылками: {metrics.get('posts_with_links', 0)}
"""
        # Добавляем лучшие посты и тренды
        best_posts = analytics.get_best_posts(subscribers_count, top_n=3)
        trends = analytics.get_trends_analysis(subscribers_count)
        stats_text += f"\n📈 Тренды:\n👀 Просмотры: {trends.get('views_trend', 'неизвестно')}\n📊 ER: {trends.get('engagement_trend', 'неизвестно')}\n"
        if best_posts:
            stats_text += "\n🏆 Лучшие посты:\n"
            for post in best_posts:
                stats_text += f"📅 {post['date']}: {post['text']} (ER: {post['engagement_rate']}%, Просмотры: {post['views']:,})\n"
        
        await message.answer(stats_text)
        
    except Exception as e:
        logger.error(f"Ошибка в команде stats: {e}")
        await message.answer("❌ Произошла ошибка при получении статистики. Попробуйте снова.")
        await state.clear()

@router.message(StatsState.waiting_for_subscribers)
async def process_subscribers_count(message: types.Message, state: FSMContext):
    """Handle subscriber count input for stats or report"""
    try:
        # Проверяем, является ли ввод числом
        if not message.text.isdigit():
            await message.answer("❌ Пожалуйста, введите число подписчиков (например: 10000).")
            return
        
        subscribers_count = int(message.text)
        state_data = await state.get_data()
        username = state_data.get('username')
        command = state_data.get('command')
        
        if not username or not command:
            await message.answer("❌ Ошибка: контекст потерян. Пожалуйста, начните с команды /stats или /report.")
            await state.clear()
            return
        
        if not analytics.load_channel_data(username, days_back=30):
            await message.answer(f"❌ Не удалось загрузить данные для канала @{username}.")
            await state.clear()
            return
        
        if command == 'stats':
            metrics = analytics.get_basic_metrics(subscribers_count)
            if not metrics:
                await message.answer(f"❌ Не удалось получить статистику для канала @{username}.")
                await state.clear()
                return
            
            # Формируем статистику
            stats_text = f"""
📊 Статистика канала @{username}
👥 Подписчиков: {subscribers_count:,}
📝 Всего постов: {metrics.get('total_posts', 0)}
👀 Средние просмотры: {metrics.get('avg_views', 0):.0f}
📈 Средний ER: {metrics.get('avg_engagement_rate', 0):.2f}%
👍 Всего реакций: {metrics.get('total_reactions', 0):,}
🔄 Всего репостов: {metrics.get('total_forwards', 0):,}
💬 Всего комментариев: {metrics.get('total_replies', 0):,}
🌟 Лучший пост (просмотры): {metrics.get('best_post_views', 0):,}
🚀 Лучший пост (ER): {metrics.get('best_post_engagement', 0):.2f}%
🎥 Постов с медиа: {metrics.get('posts_with_media', 0)}
🔗 Постов с ссылками: {metrics.get('posts_with_links', 0)}
"""
            best_posts = analytics.get_best_posts(subscribers_count, top_n=3)
            trends = analytics.get_trends_analysis(subscribers_count)
            stats_text += f"\n📈 Тренды:\n👀 Просмотры: {trends.get('views_trend', 'неизвестно')}\n📊 ER: {trends.get('engagement_trend', 'неизвестно')}\n"
            if best_posts:
                stats_text += "\n🏆 Лучшие посты:\n"
                for post in best_posts:
                    stats_text += f"📅 {post['date']}: {post['text']} (ER: {post['engagement_rate']}%, Просмотры: {post['views']:,})\n"
            
            await message.answer(stats_text)
        
        elif command == 'report':
            text_report = report_generator.generate_text_report(username, subscribers_count)
            if text_report.startswith("Error"):
                await message.answer(f"❌ {text_report}")
                await state.clear()
                return
            
            if len(text_report) > 4096:
                chunks = [text_report[i:i+4096] for i in range(0, len(text_report), 4096)]
                for chunk in chunks:
                    await message.answer(chunk)
            else:
                await message.answer(text_report)
            
            try:
                html_path = report_generator.generate_html_report(username, subscribers_count)
                if not html_path.startswith("Error"):
                    html_file = FSInputFile(html_path)
                    await message.answer_document(
                        html_file,
                        caption=f"📊 HTML отчет для канала @{username}"
                    )
                chart_path = analytics.create_engagement_chart(subscribers_count, f"reports/{username}_chart.html")
                if chart_path:
                    chart_file = FSInputFile(chart_path)
                    await message.answer_document(
                        chart_file,
                        caption=f"📈 График аналитики для канала @{username}"
                    )
            except Exception as e:
                logger.error(f"Ошибка при отправке HTML отчета или графика: {e}")
                await message.answer("⚠️ Не удалось сгенерировать HTML отчет или график.")
        
        # Очищаем состояние
        await state.clear()
        
    except Exception as e:
        logger.error(f"Ошибка при обработке количества подписчиков: {e}")
        await message.answer("❌ Произошла ошибка при обработке количества подписчиков. Попробуйте снова.")
        await state.clear()

@router.message()
async def handle_text(message: types.Message, state: FSMContext):
    """Handle text messages (fallback for non-command messages)"""
    try:
        current_state = await state.get_state()
        if current_state:
            await message.answer(
                "🤖 Пожалуйста, завершите предыдущее действие (например, введите число подписчиков)."
            )
        else:
            await message.answer(
                "🤖 Используйте команды для работы с ботом:\n"
                "/start - начать работу\n"
                "/help - справка\n"
                "/stats <username> - статистика канала\n"
                "/report <username> - отчет"
            )
            
    except Exception as e:
        logger.error(f"Ошибка при обработке текстового сообщения: {e}")
        await message.answer("❌ Произошла ошибка при обработке сообщения.")

@router.message(Command("report"))
async def cmd_report(message: types.Message):
    """Report command handler"""
    try:
        # Extract username from command
        args = message.text.split()
        if len(args) < 2:
            await message.answer("❌ Пожалуйста, укажите username канала.\nПример: /report example_channel")
            return
        
        username = args[1].lstrip('@')
        
        await message.answer(f"📋 Генерирую отчет для канала @{username}...")
        
        # Get channel from database
        channel = db_manager.get_channel_by_username(username)
        if not channel:
            await message.answer(f"❌ Канал @{username} не найден в базе данных.\nДобавьте его командой /add_channel {username}")
            return
        
        # Получаем subscribers_count из базы
        subscribers_count = channel.subscribers_count
        if subscribers_count <= 0:
            await message.answer("❌ Количество подписчиков не указано в базе. Обновите канал командой /update или добавьте вручную.")
            return
        
        # Generate text report
        text_report = report_generator.generate_text_report(username, subscribers_count)
        
        if text_report.startswith("Error"):
            await message.answer(f"❌ {text_report}")
            return
        
        # Send report in chunks if it's too long
        if len(text_report) > 4096:
            chunks = [text_report[i:i+4096] for i in range(0, len(text_report), 4096)]
            for chunk in chunks:
                await message.answer(chunk)
        else:
            await message.answer(text_report)
        
        # Generate and send HTML report
        try:
            html_path = report_generator.generate_html_report(username, subscribers_count)
            if not html_path.startswith("Error"):
                html_file = FSInputFile(html_path)
                await message.answer_document(
                    html_file,
                    caption=f"📊 HTML отчет для канала @{username}"
                )
        except Exception as e:
            logger.error(f"Error sending HTML report: {e}")
            await message.answer("⚠️ Не удалось сгенерировать HTML отчет.")
        
    except Exception as e:
        logger.error(f"Error in report command: {e}")
        await message.answer("❌ Произошла ошибка при генерации отчета.")

@router.message(Command("update"))
async def cmd_update(message: types.Message):
    """Update channel data command handler"""
    try:
        # Extract username from command
        args = message.text.split()
        if len(args) < 2:
            await message.answer("❌ Пожалуйста, укажите username канала.\nПример: /update example_channel")
            return
        
        username = args[1].lstrip('@')
        
        # Check if user is admin
        if message.from_user.id != Config.ADMIN_USER_ID:
            await message.answer("❌ У вас нет прав для обновления данных.")
            return
        
        await message.answer(f"🔄 Обновляю данные канала @{username}...")
        
        # Update channel data
        async with TelegramParser() as parser:
            success = await parser.update_channel_data(username, limit=50)
            
            if success:
                channel = db_manager.get_channel_by_username(username)
                
                # Автоматический парсинг количества подписчиков
                try:
                    chat = await bot.get_chat(f'@{username}')
                    subscribers_count = chat.members_count
                    channel.subscribers_count = subscribers_count
                    with db_manager.get_session() as session:
                        session.commit()
                    await message.answer(f"👥 Подписчиков обновлено: {subscribers_count:,}")
                except Exception as e:
                    logger.error(f"Ошибка при обновлении подписчиков для @{username}: {e}")
                    await message.answer("⚠️ Не удалось обновить количество подписчиков автоматически.")
                
                await message.answer(
                    f"✅ Данные канала @{username} обновлены!\n"
                    f"📊 Всего постов в базе: {len(channel.posts) if channel else 0}"
                )
            else:
                await message.answer(f"❌ Не удалось обновить данные канала @{username}.")
                
    except Exception as e:
        logger.error(f"Error in update command: {e}")
        await message.answer("❌ Произошла ошибка при обновлении данных.")

@router.message(Command("list"))
async def cmd_list(message: types.Message):
    """List tracked channels command handler"""
    try:
        # Check if user is admin
        if message.from_user.id != Config.ADMIN_USER_ID:
            await message.answer("❌ У вас нет прав для просмотра списка каналов.")
            return
        
        channels = db_manager.get_all_channels()
        
        if not channels:
            await message.answer("📋 Нет отслеживаемых каналов.")
            return
        
        channels_text = "📋 Отслеживаемые каналы:\n\n"
        for channel in channels:
            posts_count = len(channel.posts) if channel.posts else 0
            channels_text += f"• @{channel.username} - {channel.title}\n"
            channels_text += f"  📊 Постов: {posts_count}\n"
            channels_text += f"  📅 Добавлен: {channel.created_at.strftime('%Y-%m-%d')}\n\n"
        
        await message.answer(channels_text)
        
    except Exception as e:
        logger.error(f"Error in list command: {e}")
        await message.answer("❌ Произошла ошибка при получении списка каналов.")

@router.message(StatsState.waiting_for_subscribers)
async def handle_text(message: types.Message):
    """Handle text messages (for subscriber count input)"""
    try:
        # Check if message is a number (subscriber count)
        if message.text.isdigit():
            subscriber_count = int(message.text)
            
            # In a real implementation, you'd store this context
            # and associate it with the previous command
            await message.answer(
                f"📊 Количество подписчиков: {subscriber_count:,}\n"
                f"Для получения статистики используйте команду:\n"
                f"/stats <username>"
            )
        else:
            await message.answer(
                "🤖 Используйте команды для работы с ботом:\n"
                "/start - начать работу\n"
                "/help - справка\n"
                "/stats <username> - статистика канала\n"
                "/report <username> - отчет"
            )
            
    except Exception as e:
        logger.error(f"Error handling text message: {e}")
        await message.answer("❌ Произошла ошибка при обработке сообщения.")

async def main():
    """Main function to start the bot"""
    try:
        # Include router
        dp.include_router(router)
        
        # Create database tables
        db_manager.create_tables()
        logger.info("Database tables created")
        
        # Start bot
        logger.info("Starting Telegram bot...")
        await dp.start_polling(bot)
        
    except Exception as e:
        logger.error(f"Error starting bot: {e}")
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
