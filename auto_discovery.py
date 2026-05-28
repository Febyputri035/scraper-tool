import cloudscraper
from bs4 import BeautifulSoup
from typing import List, Set
from config import Config
import time
import re

class AnimeDiscovery:
    def __init__(self):
        self.scraper = cloudscraper.create_scraper(
            browser={
                'browser': 'chrome',
                'platform': 'windows',
                'mobile': False
            }
        )
        self.proxies = Config.get_proxies()
        self.base_url = Config.TARGET_URL
    
    def get_page(self, url: str) -> BeautifulSoup:
        """Fetch and parse page"""
        try:
            response = self.scraper.get(
                url,
                proxies=self.proxies,
                timeout=Config.REQUEST_TIMEOUT
            )
            if response.status_code == 200:
                return BeautifulSoup(response.content, 'html.parser')
            return None
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def discover_anime_list(self) -> List[str]:
        """Discover all anime from list page"""
        print("Discovering anime from list page...")
        list_url = f"{self.base_url}/seri/list-mode/"
        
        soup = self.get_page(list_url)
        if not soup:
            return []
        
        anime_urls = []
        
        # Find all links containing /seri/
        all_links = soup.find_all('a', href=True)
        
        for link in all_links:
            href = link.get('href', '')
            
            # Filter: must contain /seri/ but not /seri/list-mode/
            if '/seri/' in href and '/seri/list-mode/' not in href:
                # Convert to full URL if needed
                if href.startswith('http'):
                    full_url = href
                else:
                    full_url = f"{self.base_url}{href}" if href.startswith('/') else href
                
                anime_urls.append(full_url)
        
        # Remove duplicates
        anime_urls = list(set(anime_urls))
        
        print(f"Found {len(anime_urls)} anime")
        return anime_urls
    
    def discover_episodes_from_anime(self, anime_url: str) -> List[str]:
        """Discover all episodes from anime detail page"""
        print(f"Discovering episodes from: {anime_url}")
        
        soup = self.get_page(anime_url)
        if not soup:
            return []
        
        episode_urls = []
        
        # Find all episode links
        # Pattern: links containing "episode" and "subtitle-indonesia"
        all_links = soup.find_all('a', href=True)
        
        for link in all_links:
            href = link.get('href', '')
            
            # Filter: must contain both "episode" and "subtitle-indonesia"
            if 'episode' in href.lower() and 'subtitle-indonesia' in href.lower():
                # Convert to full URL if needed
                if href.startswith('http'):
                    full_url = href
                else:
                    full_url = f"{self.base_url}{href}" if href.startswith('/') else href
                
                episode_urls.append(full_url)
        
        # Remove duplicates
        episode_urls = list(set(episode_urls))
        
        print(f"  Found {len(episode_urls)} episodes")
        return episode_urls
    
    def discover_all_episodes(self, limit_anime: int = None) -> List[str]:
        """Discover all episodes from all anime"""
        print("Starting full discovery...")
        
        # Get all anime
        anime_list = self.discover_anime_list()
        
        if limit_anime:
            anime_list = anime_list[:limit_anime]
            print(f"Limited to {limit_anime} anime for testing")
        
        all_episodes = []
        
        for i, anime_url in enumerate(anime_list, 1):
            print(f"\n[{i}/{len(anime_list)}] Processing anime...")
            episodes = self.discover_episodes_from_anime(anime_url)
            all_episodes.extend(episodes)
            
            # Delay to avoid rate limiting
            if i < len(anime_list):
                time.sleep(2)
        
        print(f"\n{'='*50}")
        print(f"Total episodes discovered: {len(all_episodes)}")
        print(f"{'='*50}")
        
        return all_episodes
    
    def save_to_file(self, episodes: List[str], filename: str = "episodes.txt"):
        """Save discovered episodes to file"""
        try:
            # Read existing URLs to avoid duplicates
            existing = set()
            try:
                with open(filename, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            existing.add(line)
            except FileNotFoundError:
                pass
            
            # Add new URLs
            new_urls = [url for url in episodes if url not in existing]
            
            if new_urls:
                with open(filename, 'a') as f:
                    for url in new_urls:
                        f.write(f"{url}\n")
                print(f"Added {len(new_urls)} new episodes to {filename}")
            else:
                print("No new episodes to add")
            
            return len(new_urls)
        except Exception as e:
            print(f"Error saving to file: {e}")
            return 0

# CLI usage
if __name__ == "__main__":
    import sys
    
    discovery = AnimeDiscovery()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "list":
            # Discover anime list only
            anime_list = discovery.discover_anime_list()
            for url in anime_list:
                print(url)
        
        elif sys.argv[1] == "anime":
            # Discover episodes from specific anime
            if len(sys.argv) > 2:
                anime_url = sys.argv[2]
                episodes = discovery.discover_episodes_from_anime(anime_url)
                for url in episodes:
                    print(url)
        
        elif sys.argv[1] == "all":
            # Discover all episodes
            limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
            episodes = discovery.discover_all_episodes(limit_anime=limit)
            discovery.save_to_file(episodes)
    else:
        print("Usage:")
        print("  python auto_discovery.py list              # List all anime")
        print("  python auto_discovery.py anime <URL>       # List episodes from anime")
        print("  python auto_discovery.py all [limit]       # Discover all episodes")
