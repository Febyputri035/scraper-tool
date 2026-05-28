import cloudscraper
from bs4 import BeautifulSoup
import base64
import re
from typing import List, Dict
from config import Config
from database import save_stream_links
from notifier import notifier
import time

class AnimeStreamScraper:
    def __init__(self):
        self.scraper = cloudscraper.create_scraper(
            browser={
                'browser': 'chrome',
                'platform': 'windows',
                'mobile': False
            }
        )
        self.proxies = Config.get_proxies()
        
    def decode_stream_url(self, encoded_value: str) -> str:
        """Decode base64 encoded iframe and extract stream URL"""
        try:
            # Decode base64
            decoded = base64.b64decode(encoded_value).decode('utf-8')
            
            # Extract src URL from iframe using regex
            match = re.search(r'src="([^"]+)"', decoded)
            if match:
                return match.group(1)
            return None
        except Exception as e:
            print(f"Error decoding stream URL: {e}")
            return None
    
    def scrape_episode_page(self, episode_url: str) -> List[Dict[str, str]]:
        """Scrape stream links from episode page"""
        print(f"Scraping: {episode_url}")
        
        try:
            # Make request with cloudscraper (bypasses Cloudflare)
            response = self.scraper.get(
                episode_url,
                proxies=self.proxies,
                timeout=Config.REQUEST_TIMEOUT
            )
            
            if response.status_code != 200:
                notifier.warning(f"Failed to fetch page: {episode_url} (Status: {response.status_code})")
                print(f"Failed to fetch page: {response.status_code}")
                return []
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find select element with class="mirror"
            select_element = soup.find('select', {'class': 'mirror'})
            
            if not select_element:
                notifier.error(f"Mirror select not found at {episode_url} - Website structure might have changed!")
                print("No mirror select element found")
                return []
            
            # Extract all options
            options = select_element.find_all('option')
            
            stream_links = []
            for option in options:
                value = option.get('value', '')
                server_name = option.text.strip()
                
                # Skip empty values or "Select Video Server"
                if not value or server_name == "Select Video Server":
                    continue
                
                # Decode stream URL
                stream_url = self.decode_stream_url(value)
                
                if stream_url:
                    stream_links.append({
                        'server_name': server_name,
                        'stream_url': stream_url
                    })
                    print(f"  ✓ Found: {server_name} -> {stream_url}")
            
            return stream_links
            
        except Exception as e:
            notifier.error(f"Error scraping episode {episode_url}: {e}")
            print(f"Error scraping episode: {e}")
            return []
    
    def scrape_and_save(self, episode_url: str, ttl_hours: int = 6) -> bool:
        """Scrape episode and save to database with TTL"""
        links = self.scrape_episode_page(episode_url)
        
        if links:
            success = save_stream_links(episode_url, links, ttl_hours=ttl_hours)
            if success:
                print(f"✓ Saved {len(links)} links to database (expires in {ttl_hours}h)")
                return True
        
        return False
    
    def scrape_multiple_episodes(self, episode_urls: List[str]):
        """Scrape multiple episodes with delay"""
        results = {
            'success': 0,
            'failed': 0,
            'total': len(episode_urls)
        }
        
        for i, url in enumerate(episode_urls, 1):
            print(f"\n[{i}/{len(episode_urls)}] Processing: {url}")
            
            if self.scrape_and_save(url):
                results['success'] += 1
            else:
                results['failed'] += 1
            
            # Add delay between requests to avoid rate limiting
            if i < len(episode_urls):
                time.sleep(2)
        
        print(f"\n{'='*50}")
        print(f"Scraping completed!")
        print(f"Success: {results['success']}")
        print(f"Failed: {results['failed']}")
        print(f"Total: {results['total']}")
        print(f"{'='*50}")
        
        # Send notification summary
        if results['failed'] > 0:
            failure_rate = (results['failed'] / results['total']) * 100
            if failure_rate > 20:  # Alert if >20% failure
                notifier.alert(
                    f"High failure rate: {results['failed']}/{results['total']} ({failure_rate:.1f}%) - Check if website structure changed"
                )
            else:
                notifier.warning(f"Scraping completed with {results['failed']} failures")
        else:
            notifier.success(f"Scraping completed successfully: {results['success']} episodes")
        
        return results
    
    def read_episodes_file(self, filename: str = "episodes.txt") -> List[str]:
        """Read episode URLs from file"""
        urls = []
        try:
            with open(filename, 'r') as f:
                for line in f:
                    line = line.strip()
                    # Skip empty lines and comments
                    if line and not line.startswith('#'):
                        urls.append(line)
            print(f"Loaded {len(urls)} URLs from {filename}")
            return urls
        except FileNotFoundError:
            print(f"File {filename} not found")
            return []
        except Exception as e:
            print(f"Error reading file: {e}")
            return []

# Test function
if __name__ == "__main__":
    from database import init_db
    
    # Initialize database
    init_db()
    
    scraper = AnimeStreamScraper()
    
    # Read from episodes.txt and scrape all
    episode_urls = scraper.read_episodes_file("episodes.txt")
    
    if episode_urls:
        scraper.scrape_multiple_episodes(episode_urls)
    else:
        print("No episodes to scrape. Add URLs to episodes.txt")
