import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict, Any
import re

from telethon import TelegramClient
from telethon.errors import FloodWaitError, ChannelPrivateError, UsernameNotOccupiedError
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.types import Message, Channel, User, InputChannel
from telethon.sessions import StringSession

from config import Config
from database import db_manager

# Configure logging
logger = logging.getLogger(__name__)

class TelegramParser:
    def __init__(self):
        self.client = None
        self.session_path = f"{Config.SESSIONS_DIR}/telegram_session"
        
    async def __aenter__(self):
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.disconnect()
    
    async def connect(self):
        """Connect to Telegram API"""
        try:
            # Configure proxy if provided
            proxy = None
            if Config.PROXY_URL:
                from telethon.network import ConnectionTcpFull
                proxy = {
                    'proxy_type': 'socks5',
                    'addr': Config.PROXY_URL.split('://')[1].split(':')[0],
                    'port': int(Config.PROXY_URL.split(':')[-1]),
                    'username': Config.PROXY_URL.split('://')[1].split(':')[0] if '@' in Config.PROXY_URL else None,
                    'password': Config.PROXY_URL.split(':')[1].split('@')[0] if '@' in Config.PROXY_URL else None,
                }
            
            self.client = TelegramClient(
                self.session_path,
                Config.API_ID,
                Config.API_HASH,
                proxy=proxy
            )
            
            await self.client.start(bot_token=Config.BOT_TOKEN)
            logger.info("Connected to Telegram API successfully")
            
        except Exception as e:
            logger.error(f"Failed to connect to Telegram API: {e}")
            raise
    
    async def disconnect(self):
        """Disconnect from Telegram API"""
        if self.client:
            await self.client.disconnect()
            logger.info("Disconnected from Telegram API")

    async def get_channel_info(self, username: str) -> Optional[Dict[str, Any]]:
        try:
            username = username.lstrip('@')
            entity = await self.client.get_entity(username)

            if isinstance(entity, Channel):
                # Преобразуем Channel → InputChannel
                input_channel = InputChannel(entity.id, entity.access_hash)

                # Запрашиваем полную инфу
                full = await self.client(GetFullChannelRequest(input_channel))
                subscribers_count = full.full_chat.participants_count

                return {
                    'channel_id': entity.id,
                    'username': entity.username,
                    'title': entity.title,
                    'description': getattr(entity, 'about', '') or '',
                    'subscribers_count': subscribers_count,
                    'is_private': entity.broadcast and not entity.megagroup
                }
            else:
                logger.warning(f"Entity {username} is not a channel")
                return None

        except UsernameNotOccupiedError:
            logger.error(f"Channel {username} does not exist")
            return None
        except ChannelPrivateError:
            logger.error(f"Channel {username} is private")
            return None
        except Exception as e:
            logger.error(f"Error getting channel info for {username}: {e}")
            return None

    async def parse_channel_messages(self, username: str, limit: int = 100, days_back: int = 30) -> List[Dict[str, Any]]:
        """Parse channel messages"""
        try:
            username = username.lstrip('@')
            messages_data = []
            
            # Calculate date filter
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
            
            async for message in self.client.iter_messages(username, limit=limit):
                # Skip messages older than cutoff date
                if message.date < cutoff_date:
                    continue
                
                # Skip service messages
                if not isinstance(message, Message):
                    continue
                
                # Extract message data
                message_data = await self._extract_message_data(message)
                if message_data:
                    messages_data.append(message_data)
                
                # Add delay to avoid flood limits
                await asyncio.sleep(Config.FLOOD_WAIT_DELAY)
            
            logger.info(f"Parsed {len(messages_data)} messages from {username}")
            return messages_data
            
        except FloodWaitError as e:
            logger.warning(f"Flood wait error: {e.seconds} seconds")
            await asyncio.sleep(e.seconds)
            return []
        except Exception as e:
            logger.error(f"Error parsing messages from {username}: {e}")
            return []
    
    async def _extract_message_data(self, message: Message) -> Optional[Dict[str, Any]]:
        """Extract data from a single message"""
        try:
            # Basic message info
            message_data = {
                'message_id': message.id,
                'text': message.text or message.raw_text or "",
                'date': message.date,
                'views': getattr(message, 'views', 0) or 0,
                'forwards': getattr(message, 'forwards', 0) or 0,
                'replies': 0,  # Will be calculated separately
                'reactions_count': 0,
                'reactions_data': None,
                'media_type': None,
                'media_url': None,
                'links': None
            }
            
            # Extract reactions
            if hasattr(message, 'reactions') and message.reactions:
                reactions_data = []
                total_reactions = 0
                
                for reaction in message.reactions.results:
                    reaction_info = {
                        'emoji': reaction.reaction.emoji if hasattr(reaction.reaction, 'emoji') else '👍',
                        'count': reaction.count
                    }
                    reactions_data.append(reaction_info)
                    total_reactions += reaction.count
                
                message_data['reactions_count'] = total_reactions
                message_data['reactions_data'] = json.dumps(reactions_data)
            
            # Extract media information
            if message.media:
                media_type = type(message.media).__name__
                message_data['media_type'] = media_type
                
                # Try to get media URL (this might not work for all media types)
                try:
                    if hasattr(message.media, 'photo'):
                        message_data['media_url'] = f"photo_{message.id}"
                    elif hasattr(message.media, 'document'):
                        message_data['media_url'] = f"document_{message.id}"
                except:
                    pass
            
            # Extract links from text
            links = self._extract_links(message_data['text'])
            if links:
                message_data['links'] = json.dumps(links)
            
            return message_data
            
        except Exception as e:
            logger.error(f"Error extracting message data: {e}")
            return None
    
    def _extract_links(self, text: str) -> List[str]:
        """Extract links from text"""
        if not text:
            return []
        
        # URL pattern
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        urls = re.findall(url_pattern, text)
        
        # Telegram links
        telegram_pattern = r't\.me/[a-zA-Z0-9_]+'
        telegram_links = re.findall(telegram_pattern, text)
        
        return urls + telegram_links
    
    async def save_channel_data(self, username: str, limit: int = 100, days_back: int = 30) -> int:
        """Parse and save channel data to database"""
        try:
            # Get channel info
            channel_info = await self.get_channel_info(username)
            if not channel_info:
                return 0  # Возвращаем 0, если информация о канале не получена
            
            # Save channel to database
            channel = db_manager.add_channel(
                channel_id=channel_info['channel_id'],
                username=channel_info['username'],
                title=channel_info['title'],
                description=channel_info['description']
            )
            
            # Parse messages
            messages_data = await self.parse_channel_messages(username, limit, days_back)
            
            # Save messages to database
            for message_data in messages_data:
                # Calculate engagement rate
                total_engagement = (message_data['reactions_count'] + 
                                    message_data['replies'] + 
                                    message_data['forwards'])
                
                subscribers = channel_info['subscribers_count'] or 1
                engagement_rate = (total_engagement / subscribers) * 100
                
                db_manager.add_post(
                    message_id=message_data['message_id'],
                    channel_id=channel.id,
                    text=message_data['text'],
                    date=message_data['date'],
                    views=message_data['views'],
                    forwards=message_data['forwards'],
                    replies=message_data['replies'],
                    reactions_count=message_data['reactions_count'],
                    reactions_data=message_data['reactions_data'],
                    media_type=message_data['media_type'],
                    media_url=message_data['media_url'],
                    links=message_data['links']
                )
            
            logger.info(f"Successfully saved data for channel {username}")
            return len(messages_data)  # Возвращаем количество сохраненных постов
                
        except Exception as e:
            logger.error(f"Error saving channel data for {username}: {e}")
            return 0  # Возвращаем 0 в случае любой ошибки

    async def update_channel_data(self, username: str, limit: int = 50) -> int:
        """Update existing channel data with new posts"""
        try:
            # Get channel from database
            channel = db_manager.get_channel_by_username(username)
            if not channel:
                logger.warning(f"Channel {username} not found in database")
                return 0

            # Parse recent messages
            messages_data = await self.parse_channel_messages(username, limit, days_back=7)

            # Save new messages
            for message_data in messages_data:
                db_manager.add_post(
                    message_id=message_data['message_id'],
                    channel_id=channel.id,
                    text=message_data['text'],
                    date=message_data['date'],
                    views=message_data['views'],
                    forwards=message_data['forwards'],
                    replies=message_data['replies'],
                    reactions_count=message_data['reactions_count'],
                    reactions_data=message_data['reactions_data'],
                    media_type=message_data['media_type'],
                    media_url=message_data['media_url'],
                    links=message_data['links']
                )

            logger.info(f"Successfully updated data for channel {username}")
            return len(messages_data) # Возвращаем количество обновленных постов

        except Exception as e:
            logger.error(f"Error updating channel data for {username}: {e}")
            return 0

# Example usage
async def main():
    """Example usage of the parser"""
    async with TelegramParser() as parser:
        # Parse a channel
        success = await parser.save_channel_data("example_channel", limit=50, days_back=7)
        if success:
            print("Channel data saved successfully")
        else:
            print("Failed to save channel data")

if __name__ == "__main__":
    asyncio.run(main())
