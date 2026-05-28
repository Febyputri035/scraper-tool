from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from scraper import AnimeStreamScraper
from config import Config
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ScraperScheduler:
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.scraper = AnimeStreamScraper()
    
    def discovery_job(self):
        """Auto-discovery job that runs daily"""
        logger.info("Starting auto-discovery job...")
        
        try:
            from auto_discovery import AnimeDiscovery
            from notifier import notifier
            
            discovery = AnimeDiscovery()
            episodes = discovery.discover_all_episodes()
            new_count = discovery.save_to_file(episodes)
            
            if new_count > 0:
                notifier.success(f"Discovery completed: {new_count} new episodes found")
                logger.info(f"Discovery completed: {new_count} new episodes")
            else:
                notifier.info("Discovery completed: No new episodes")
                logger.info("Discovery completed: No new episodes")
        
        except Exception as e:
            from notifier import notifier
            notifier.error(f"Discovery job failed: {e}")
            logger.error(f"Discovery job failed: {e}")
    
    def refresh_job(self):
        """Refresh expired links with SMART validation"""
        logger.info("Starting link refresh job (SMART MODE)...")
        
        try:
            from link_validator import LinkValidator
            from notifier import notifier
            
            validator = LinkValidator()
            results = validator.refresh_expired_links_smart()
            
            if results['total'] > 0:
                efficiency = (results['extended'] / results['total'] * 100) if results['total'] > 0 else 0
                
                message = (
                    f"Link refresh completed:\n"
                    f"  - Extended TTL: {results['extended']} episodes\n"
                    f"  - Re-scraped: {results['rescraped']} episodes\n"
                    f"  - Failed: {results['failed']} episodes\n"
                    f"  - Efficiency: {efficiency:.1f}% saved from re-scraping"
                )
                
                if results['failed'] > 0:
                    notifier.warning(message)
                else:
                    notifier.success(message)
                
                logger.info(f"Link refresh completed: {results}")
            else:
                notifier.info("Link refresh completed: No expired links")
                logger.info("Link refresh completed: No expired links")
        
        except Exception as e:
            from notifier import notifier
            notifier.error(f"Link refresh failed: {e}")
            logger.error(f"Link refresh failed: {e}")
        
    def scrape_job(self):
        """Job that runs on schedule"""
        logger.info("Starting scheduled scraping job...")
        
        # Read episode URLs from file
        episode_urls = self.scraper.read_episodes_file("episodes.txt")
        
        if not episode_urls:
            logger.warning("No episode URLs found in episodes.txt")
            return
        
        results = self.scraper.scrape_multiple_episodes(episode_urls)
        logger.info(f"Scheduled job completed: {results}")
    
    def start(self):
        """Start the scheduler"""
        # Parse cron schedule from config
        cron_parts = Config.CRON_SCHEDULE.split()
        
        if len(cron_parts) == 5:
            minute, hour, day, month, day_of_week = cron_parts
            
            # Scrape job
            self.scheduler.add_job(
                self.scrape_job,
                CronTrigger(
                    minute=minute,
                    hour=hour,
                    day=day,
                    month=month,
                    day_of_week=day_of_week
                ),
                id='scrape_job',
                name='Scrape anime episodes',
                replace_existing=True
            )
            
            # Discovery job (runs daily at 2 AM)
            self.scheduler.add_job(
                self.discovery_job,
                CronTrigger(
                    minute=0,
                    hour=2,
                    day='*',
                    month='*',
                    day_of_week='*'
                ),
                id='discovery_job',
                name='Auto-discover new episodes',
                replace_existing=True
            )
            
            # Refresh job (runs every 3 hours) - NOW WITH SMART VALIDATION
            self.scheduler.add_job(
                self.refresh_job,
                CronTrigger(
                    minute=0,
                    hour='*/3',
                    day='*',
                    month='*',
                    day_of_week='*'
                ),
                id='refresh_job',
                name='Refresh expired links (SMART)',
                replace_existing=True
            )
            
            self.scheduler.start()
            logger.info(f"Scheduler started")
            logger.info(f"  - Scrape job: {Config.CRON_SCHEDULE}")
            logger.info(f"  - Discovery job: Daily at 2:00 AM")
            logger.info(f"  - Refresh job: Every 3 hours (SMART MODE)")
        else:
            logger.error("Invalid cron schedule format")
    
    def stop(self):
        """Stop the scheduler"""
        self.scheduler.shutdown()
        logger.info("Scheduler stopped")

if __name__ == "__main__":
    from database import init_db
    
    # Initialize database
    init_db()
    
    scheduler = ScraperScheduler()
    scheduler.start()
    
    # Keep the script running
    try:
        import time
        while True:
            time.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        scheduler.stop()
