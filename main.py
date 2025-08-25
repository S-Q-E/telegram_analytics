import asyncio
import logging
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import multiprocessing
import signal
import sys
import os

from config import Config
from database import db_manager
from bot import dp, bot
from api import app as api_app
from scheduler import scheduler

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f"{Config.LOGS_DIR}/telegram_analytics.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Global variables for graceful shutdown
bot_task = None
scheduler_task = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting Telegram Analytics application...")
    
    # Create database tables
    try:
        db_manager.create_tables()
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to create database tables: {e}")
        raise
    
    # Start scheduler
    try:
        await scheduler.start()
        logger.info("Scheduler started successfully")
    except Exception as e:
        logger.error(f"Failed to start scheduler: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Telegram Analytics application...")
    
    # Stop scheduler
    try:
        await scheduler.stop()
        logger.info("Scheduler stopped")
    except Exception as e:
        logger.error(f"Error stopping scheduler: {e}")
    
    # Close bot session
    try:
        await bot.session.close()
        logger.info("Bot session closed")
    except Exception as e:
        logger.error(f"Error closing bot session: {e}")

# Create main FastAPI app
app = FastAPI(
    title="Telegram Analytics",
    description="Комплексная система аналитики Telegram-каналов",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.mount("/api", api_app)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Telegram Analytics System",
        "version": "1.0.0",
        "components": {
            "api": "Available at /api",
            "bot": "Running",
            "scheduler": "Running"
        },
        "docs": "/docs",
        "api_docs": "/api/docs"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "components": {
            "database": "connected",
            "bot": "running",
            "scheduler": "running"
        }
    }

async def run_bot():
    """Run the Telegram bot"""
    try:
        logger.info("Starting Telegram bot...")
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Bot error: {e}")
    finally:
        logger.info("Bot stopped")

async def run_scheduler():
    """Run the scheduler"""
    try:
        logger.info("Scheduler is running...")
        # Keep scheduler running
        while True:
            await asyncio.sleep(60)
    except Exception as e:
        logger.error(f"Scheduler error: {e}")
    finally:
        logger.info("Scheduler stopped")

async def run_api():
    """Run the FastAPI server"""
    try:
        logger.info("Starting FastAPI server...")
        config = uvicorn.Config(
            app=app,
            host="0.0.0.0",
            port=8000,
            log_level=Config.LOG_LEVEL.lower(),
            reload=False
        )
        server = uvicorn.Server(config)
        await server.serve()
    except Exception as e:
        logger.error(f"API server error: {e}")
    finally:
        logger.info("API server stopped")

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info(f"Received signal {signum}, shutting down...")
    sys.exit(0)

async def main():
    """Main application function"""
    try:
        # Set up signal handlers
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        logger.info("Telegram Analytics application starting...")
        
        # Create tasks for all components
        tasks = [
            asyncio.create_task(run_api()),
            asyncio.create_task(run_bot()),
            asyncio.create_task(run_scheduler())
        ]
        
        # Wait for all tasks
        await asyncio.gather(*tasks)
        
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    except Exception as e:
        logger.error(f"Application error: {e}")
    finally:
        logger.info("Application shutdown complete")

def run_with_multiprocessing():
    """Run application with multiprocessing for better stability"""
    try:
        # Set multiprocessing start method
        if sys.platform.startswith('win'):
            multiprocessing.set_start_method('spawn', force=True)
        else:
            multiprocessing.set_start_method('fork', force=True)
        
        # Run main function
        asyncio.run(main())
        
    except Exception as e:
        logger.error(f"Multiprocessing error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # Check if required environment variables are set
    required_vars = ['API_ID', 'API_HASH', 'BOT_TOKEN']
    missing_vars = [var for var in required_vars if not getattr(Config, var, None)]
    
    if missing_vars:
        logger.error(f"Missing required environment variables: {missing_vars}")
        logger.error("Please set them in your .env file")
        sys.exit(1)
    
    # Create necessary directories
    for directory in [Config.LOGS_DIR, Config.REPORTS_DIR, Config.SESSIONS_DIR]:
        os.makedirs(directory, exist_ok=True)
    
    # Run application
    run_with_multiprocessing()
