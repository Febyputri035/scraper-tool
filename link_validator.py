from database import SessionLocal, StreamLink, extend_ttl
from scraper import AnimeStreamScraper
from datetime import datetime
import requests
from typing import List

class LinkValidator:
    def __init__(self):
        self.scraper = AnimeStreamScraper()
    
    def validate_link(self, stream_url: str, timeout: int = 5) -> bool:
        """Check if stream link is still valid"""
        try:
            response = requests.head(stream_url, timeout=timeout, allow_redirects=True)
            return response.status_code == 200
        except Exception as e:
            print(f"Link validation failed: {e}")
            return False
    
    def validate_episode_links(self, episode_url: str) -> dict:
        """Validate all links for an episode"""
        db = SessionLocal()
        try:
            links = db.query(StreamLink).filter(
                StreamLink.episode_url == episode_url
            ).all()
            
            if not links:
                return {'total': 0, 'valid': 0, 'invalid': 0, 'all_valid': False}
            
            valid_count = 0
            invalid_count = 0
            
            for link in links:
                if self.validate_link(link.stream_url):
                    valid_count += 1
                else:
                    invalid_count += 1
            
            return {
                'total': len(links),
                'valid': valid_count,
                'invalid': invalid_count,
                'all_valid': invalid_count == 0
            }
        finally:
            db.close()
    
    def get_expired_episodes(self) -> List[str]:
        """Get episodes with expired links"""
        db = SessionLocal()
        try:
            expired = db.query(StreamLink).filter(
                StreamLink.expires_at < datetime.utcnow()
            ).all()
            
            # Get unique episode URLs
            episode_urls = list(set([link.episode_url for link in expired]))
            return episode_urls
        finally:
            db.close()
    
    def get_all_episodes_with_links(self) -> List[str]:
        """Get all episodes that have links in database"""
        db = SessionLocal()
        try:
            all_links = db.query(StreamLink).all()
            episode_urls = list(set([link.episode_url for link in all_links]))
            return episode_urls
        finally:
            db.close()
    
    def refresh_expired_links_smart(self):
        """Refresh expired links with validation (SMART MODE)"""
        expired_episodes = self.get_expired_episodes()
        
        if not expired_episodes:
            print("No expired links to refresh")
            return {
                'total': 0,
                'extended': 0,
                'rescraped': 0,
                'failed': 0
            }
        
        print(f"Processing {len(expired_episodes)} episodes with expired links...")
        
        extended_count = 0
        rescraped_count = 0
        failed_count = 0
        
        for i, episode_url in enumerate(expired_episodes, 1):
            print(f"\n[{i}/{len(expired_episodes)}] Checking: {episode_url}")
            
            # Validate current links
            validation = self.validate_episode_links(episode_url)
            
            if validation['all_valid']:
                # All links still valid, just extend TTL
                if extend_ttl(episode_url, hours=6):
                    extended_count += 1
                    print(f"  ✓ Links still valid, extended TTL (+6 hours)")
                else:
                    failed_count += 1
                    print(f"  ✗ Failed to extend TTL")
            else:
                # Some links invalid, re-scrape
                print(f"  ⚠ {validation['invalid']}/{validation['total']} links invalid, re-scraping...")
                if self.scraper.scrape_and_save(episode_url):
                    rescraped_count += 1
                    print(f"  ✓ Re-scraped successfully")
                else:
                    failed_count += 1
                    print(f"  ✗ Re-scrape failed")
        
        results = {
            'total': len(expired_episodes),
            'extended': extended_count,
            'rescraped': rescraped_count,
            'failed': failed_count
        }
        
        print(f"\n{'='*60}")
        print(f"Smart Refresh completed!")
        print(f"  Total processed: {results['total']}")
        print(f"  Extended TTL: {results['extended']} (links still valid)")
        print(f"  Re-scraped: {results['rescraped']} (links invalid)")
        print(f"  Failed: {results['failed']}")
        print(f"  Efficiency: {(results['extended']/results['total']*100):.1f}% saved from re-scraping")
        print(f"{'='*60}")
        
        return results
    
    def refresh_expired_links(self):
        """Refresh expired links (OLD MODE - always re-scrape)"""
        expired_episodes = self.get_expired_episodes()
        
        if not expired_episodes:
            print("No expired links to refresh")
            return 0
        
        print(f"Refreshing {len(expired_episodes)} episodes with expired links...")
        
        success_count = 0
        for i, episode_url in enumerate(expired_episodes, 1):
            print(f"[{i}/{len(expired_episodes)}] Re-scraping: {episode_url}")
            if self.scraper.scrape_and_save(episode_url):
                success_count += 1
        
        print(f"✓ Refresh completed: {success_count}/{len(expired_episodes)} successful")
        return success_count
    
    def validate_all_links(self):
        """Validate all links in database"""
        db = SessionLocal()
        try:
            all_links = db.query(StreamLink).all()
            
            print(f"Validating {len(all_links)} links...")
            
            valid_count = 0
            invalid_count = 0
            
            for i, link in enumerate(all_links, 1):
                print(f"[{i}/{len(all_links)}] Validating: {link.server_name}")
                
                if self.validate_link(link.stream_url):
                    valid_count += 1
                    print(f"  ✓ Valid")
                else:
                    invalid_count += 1
                    print(f"  ✗ Invalid")
            
            print(f"\nValidation completed:")
            print(f"  Valid: {valid_count}")
            print(f"  Invalid: {invalid_count}")
            print(f"  Total: {len(all_links)}")
            
            return {
                'valid': valid_count,
                'invalid': invalid_count,
                'total': len(all_links)
            }
        finally:
            db.close()

if __name__ == "__main__":
    import sys
    
    validator = LinkValidator()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "refresh":
            # Refresh expired links (old mode - always re-scrape)
            validator.refresh_expired_links()
        elif sys.argv[1] == "refresh-smart":
            # Refresh expired links (smart mode - validate first)
            validator.refresh_expired_links_smart()
        elif sys.argv[1] == "validate":
            # Validate all links
            validator.validate_all_links()
    else:
        print("Usage:")
        print("  python link_validator.py refresh        # Refresh expired links (always re-scrape)")
        print("  python link_validator.py refresh-smart  # Refresh expired links (validate first)")
        print("  python link_validator.py validate       # Validate all links")
