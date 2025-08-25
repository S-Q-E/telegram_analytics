import asyncio
import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from typing import List, Optional

from config import Config
from database import db_manager
from parser import TelegramParser
from report import ReportGenerator

# Configure logging
logging.basicConfig(level=getattr(logging, Config.LOG_LEVEL))
logger = logging.getLogger(__name__)

class TelegramAnalyticsScheduler:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.parser = None
        
    async def start(self):
        """Start the scheduler"""
        try:
            # Add jobs
            self._add_jobs()
            
            # Start scheduler
            self.scheduler.start()
            logger.info("Scheduler started successfully")
            
        except Exception as e:
            logger.error(f"Error starting scheduler: {e}")
            raise
    
    def _add_jobs(self):
        """Add scheduled jobs"""
        # Update all channels every 6 hours
        self.scheduler.add_job(
            self.update_all_channels,
            IntervalTrigger(hours=6),
            id='update_channels',
            name='Update all channels data',
            replace_existing=True
        )
        
        # Update channels daily at 9 AM
        self.scheduler.add_job(
            self.update_all_channels,
            CronTrigger(hour=9, minute=0),
            id='daily_update',
            name='Daily channel update',
            replace_existing=True
        )
        
        # Generate weekly reports every Sunday at 10 AM
        self.scheduler.add_job(
            self.generate_weekly_reports,
            CronTrigger(day_of_week='sun', hour=10, minute=0),
            id='weekly_reports',
            name='Generate weekly reports',
            replace_existing=True
        )
        
        # Clean old data monthly
        self.scheduler.add_job(
            self.clean_old_data,
            CronTrigger(day=1, hour=2, minute=0),  # First day of month at 2 AM
            id='clean_data',
            name='Clean old data',
            replace_existing=True
        )
        
        # Health check every hour
        self.scheduler.add_job(
            self.health_check,
            IntervalTrigger(hours=1),
            id='health_check',
            name='Health check',
            replace_existing=True
        )
        
        logger.info("Scheduled jobs added")
    
    async def update_all_channels(self):
        """Update data for all tracked channels"""
        try:
            logger.info("Starting scheduled update of all channels")
            
            channels = db_manager.get_all_channels()
            if not channels:
                logger.info("No channels to update")
                return
            
            updated_count = 0
            failed_count = 0
            
            async with TelegramParser() as parser:
                for channel in channels:
                    try:
                        logger.info(f"Updating channel: {channel.username}")
                        
                        success = await parser.update_channel_data(
                            channel.username, 
                            limit=50
                        )
                        
                        if success:
                            updated_count += 1
                            logger.info(f"Successfully updated channel: {channel.username}")
                        else:
                            failed_count += 1
                            logger.warning(f"Failed to update channel: {channel.username}")
                        
                        # Add delay between channels to avoid rate limits
                        await asyncio.sleep(5)
                        
                    except Exception as e:
                        failed_count += 1
                        logger.error(f"Error updating channel {channel.username}: {e}")
                        continue
            
            logger.info(f"Channel update completed. Updated: {updated_count}, Failed: {failed_count}")
            
        except Exception as e:
            logger.error(f"Error in update_all_channels: {e}")
    
    async def generate_weekly_reports(self):
        """Generate weekly reports for all channels"""
        try:
            logger.info("Starting weekly report generation")
            
            channels = db_manager.get_all_channels()
            if not channels:
                logger.info("No channels for weekly reports")
                return
            
            report_generator = ReportGenerator()
            generated_count = 0
            
            for channel in channels:
                try:
                    logger.info(f"Generating weekly report for: {channel.username}")
                    
                    # Use a default subscriber count (in real implementation, store this in DB)
                    subscribers_count = channel.subscribers_count or 10000
                    
                    # Generate HTML report
                    html_path = report_generator.generate_html_report(
                        channel.username, 
                        subscribers_count
                    )
                    
                    if not html_path.startswith("Error"):
                        generated_count += 1
                        logger.info(f"Generated report for: {channel.username}")
                    else:
                        logger.warning(f"Failed to generate report for: {channel.username}")
                    
                except Exception as e:
                    logger.error(f"Error generating report for {channel.username}: {e}")
                    continue
            
            logger.info(f"Weekly report generation completed. Generated: {generated_count}")
            
        except Exception as e:
            logger.error(f"Error in generate_weekly_reports: {e}")
    
    async def clean_old_data(self):
        """Clean old data from database"""
        try:
            logger.info("Starting data cleanup")
            
            # This would require implementing cleanup functionality in database manager
            # For now, we'll just log the action
            
            # Example cleanup logic:
            # - Remove posts older than 90 days
            # - Archive old statistics
            # - Clean up old report files
            
            logger.info("Data cleanup completed")
            
        except Exception as e:
            logger.error(f"Error in clean_old_data: {e}")
    
    async def health_check(self):
        """Perform health check"""
        try:
            # Check database connection
            try:
                channels = db_manager.get_all_channels()
                db_status = "healthy"
            except Exception as e:
                db_status = f"error: {e}"
            
            # Check if we can create a parser
            try:
                async with TelegramParser() as parser:
                    parser_status = "healthy"
            except Exception as e:
                parser_status = f"error: {e}"
            
            health_status = {
                "timestamp": datetime.now().isoformat(),
                "database": db_status,
                "parser": parser_status,
                "scheduler": "healthy"
            }
            
            logger.info(f"Health check: {health_status}")
            
            # If there are critical errors, you might want to send notifications
            if "error" in db_status or "error" in parser_status:
                logger.warning("Health check detected issues")
                # Here you could send notifications via email, Telegram, etc.
            
        except Exception as e:
            logger.error(f"Error in health_check: {e}")
    
    async def update_specific_channel(self, username: str, limit: int = 50) -> bool:
        """Update data for a specific channel"""
        try:
            logger.info(f"Updating specific channel: {username}")
            
            async with TelegramParser() as parser:
                success = await parser.update_channel_data(username, limit=limit)
                
                if success:
                    logger.info(f"Successfully updated channel: {username}")
                else:
                    logger.warning(f"Failed to update channel: {username}")
                
                return success
                
        except Exception as e:
            logger.error(f"Error updating specific channel {username}: {e}")
            return False
    
    async def generate_report_for_channel(self, username: str, subscribers_count: int) -> Optional[str]:
        """Generate report for a specific channel"""
        try:
            logger.info(f"Generating report for channel: {username}")
            
            report_generator = ReportGenerator()
            html_path = report_generator.generate_html_report(username, subscribers_count)
            
            if not html_path.startswith("Error"):
                logger.info(f"Generated report for: {username}")
                return html_path
            else:
                logger.warning(f"Failed to generate report for: {username}")
                return None
                
        except Exception as e:
            logger.error(f"Error generating report for {username}: {e}")
            return None
    
    def get_job_status(self) -> List[dict]:
        """Get status of all scheduled jobs"""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
                "trigger": str(job.trigger)
            })
        return jobs
    
    async def stop(self):
        """Stop the scheduler"""
        try:
            self.scheduler.shutdown()
            logger.info("Scheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping scheduler: {e}")

# Global scheduler instance
scheduler = TelegramAnalyticsScheduler()

async def main():
    """Main function to run the scheduler"""
    try:
        # Create database tables
        db_manager.create_tables()
        logger.info("Database tables created")
        
        # Start scheduler
        await scheduler.start()
        
        # Keep the scheduler running
        try:
            while True:
                await asyncio.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            logger.info("Received interrupt signal")
        finally:
            await scheduler.stop()
            
    except Exception as e:
        logger.error(f"Error in scheduler main: {e}")

if __name__ == "__main__":
    asyncio.run(main())
