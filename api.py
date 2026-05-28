from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, HttpUrl
from typing import List, Optional
from database import init_db, get_all_links, get_links_by_episode, delete_expired_links
from scraper import AnimeStreamScraper
import uvicorn

app = FastAPI(
    title="Anime Stream Scraper API",
    description="API for scraping and managing anime stream links",
    version="2.0.0"
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    init_db()
    print("✓ Database initialized")

# Request models
class ScrapeRequest(BaseModel):
    episode_url: HttpUrl
    ttl_hours: Optional[int] = 6

class ScrapeMultipleRequest(BaseModel):
    episode_urls: List[HttpUrl]
    ttl_hours: Optional[int] = 6

class AddEpisodeRequest(BaseModel):
    episode_url: HttpUrl
    save_to_file: bool = True

# Routes
@app.get("/")
async def root():
    return {
        "message": "Anime Stream Scraper API",
        "version": "2.0.0",
        "endpoints": {
            "GET /links": "Get all stream links",
            "GET /links/episode": "Get links for specific episode",
            "GET /links/episode/fresh": "Get fresh links (auto re-scrape if expired)",
            "GET /links/episode/all-servers": "Get all servers for episode",
            "POST /scrape": "Scrape single episode",
            "POST /scrape/multiple": "Scrape multiple episodes",
            "POST /episodes/add": "Add episode URL to file",
            "GET /episodes/file": "Get episode URLs from file",
            "POST /discover/all": "Auto-discover all episodes",
            "POST /discover/anime": "Discover episodes from specific anime",
            "DELETE /links/expired": "Delete expired links"
        }
    }

@app.get("/links")
async def get_links():
    """Get all stream links from database"""
    try:
        links = get_all_links()
        return {
            "success": True,
            "count": len(links),
            "data": links
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/links/episode")
async def get_episode_links(episode_url: str):
    """Get stream links for specific episode"""
    try:
        links = get_links_by_episode(episode_url)
        return {
            "success": True,
            "episode_url": episode_url,
            "count": len(links),
            "data": links
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/links/episode/fresh")
async def get_episode_links_fresh(episode_url: str, background_tasks: BackgroundTasks):
    """Get stream links, auto re-scrape if expired"""
    try:
        links = get_links_by_episode(episode_url)
        
        # Check if links expired
        if links:
            expired = any(link.get('is_expired', False) for link in links)
            
            if expired:
                # Re-scrape in background
                scraper = AnimeStreamScraper()
                background_tasks.add_task(scraper.scrape_and_save, episode_url)
                
                return {
                    "success": True,
                    "message": "Links expired, re-scraping in background",
                    "episode_url": episode_url,
                    "data": links  # Return old links while re-scraping
                }
        else:
            # No links found, scrape now
            scraper = AnimeStreamScraper()
            background_tasks.add_task(scraper.scrape_and_save, episode_url)
            
            return {
                "success": True,
                "message": "No links found, scraping in background",
                "episode_url": episode_url
            }
        
        return {
            "success": True,
            "episode_url": episode_url,
            "count": len(links),
            "data": links
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/links/episode/all-servers")
async def get_all_servers(episode_url: str):
    """Get all available servers for episode"""
    try:
        links = get_links_by_episode(episode_url)
        
        # Group by server
        servers = {}
        for link in links:
            server_name = link['server_name']
            servers[server_name] = {
                'stream_url': link['stream_url'],
                'updated_at': link['updated_at'],
                'expires_at': link.get('expires_at'),
                'is_expired': link.get('is_expired', False)
            }
        
        return {
            "success": True,
            "episode_url": episode_url,
            "servers": servers,
            "total_servers": len(servers)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/scrape")
async def scrape_episode(request: ScrapeRequest, background_tasks: BackgroundTasks):
    """Scrape single episode (runs in background)"""
    try:
        scraper = AnimeStreamScraper()
        
        # Run scraping in background
        background_tasks.add_task(
            scraper.scrape_and_save, 
            str(request.episode_url),
            request.ttl_hours
        )
        
        return {
            "success": True,
            "message": "Scraping started in background",
            "episode_url": str(request.episode_url),
            "ttl_hours": request.ttl_hours
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/scrape/multiple")
async def scrape_multiple_episodes(request: ScrapeMultipleRequest, background_tasks: BackgroundTasks):
    """Scrape multiple episodes (runs in background)"""
    try:
        scraper = AnimeStreamScraper()
        episode_urls = [str(url) for url in request.episode_urls]
        
        # Run scraping in background
        background_tasks.add_task(scraper.scrape_multiple_episodes, episode_urls)
        
        return {
            "success": True,
            "message": "Scraping started in background",
            "episode_count": len(episode_urls),
            "ttl_hours": request.ttl_hours
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/episodes/add")
async def add_episode_url(request: AddEpisodeRequest):
    """Add episode URL to episodes.txt"""
    try:
        url = str(request.episode_url)
        
        if request.save_to_file:
            # Check if URL already exists
            existing_urls = set()
            try:
                with open("episodes.txt", "r") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            existing_urls.add(line)
            except FileNotFoundError:
                pass
            
            if url in existing_urls:
                return {
                    "success": True,
                    "message": "Episode URL already exists",
                    "episode_url": url
                }
            
            # Append to file
            with open("episodes.txt", "a") as f:
                f.write(f"{url}\n")
        
        return {
            "success": True,
            "message": "Episode URL added",
            "episode_url": url
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/episodes/file")
async def get_episodes_from_file():
    """Get episode URLs from episodes.txt"""
    try:
        scraper = AnimeStreamScraper()
        urls = scraper.read_episodes_file("episodes.txt")
        return {
            "success": True,
            "count": len(urls),
            "urls": urls
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/discover/all")
async def discover_all_episodes(background_tasks: BackgroundTasks, limit: Optional[int] = None):
    """Auto-discover all episodes and save to file"""
    try:
        from auto_discovery import AnimeDiscovery
        
        def run_discovery():
            discovery = AnimeDiscovery()
            episodes = discovery.discover_all_episodes(limit_anime=limit)
            discovery.save_to_file(episodes)
        
        background_tasks.add_task(run_discovery)
        
        return {
            "success": True,
            "message": "Discovery started in background",
            "limit": limit
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/discover/anime")
async def discover_anime_episodes(anime_url: HttpUrl, background_tasks: BackgroundTasks):
    """Discover episodes from specific anime"""
    try:
        from auto_discovery import AnimeDiscovery
        
        def run_discovery():
            discovery = AnimeDiscovery()
            episodes = discovery.discover_episodes_from_anime(str(anime_url))
            discovery.save_to_file(episodes)
        
        background_tasks.add_task(run_discovery)
        
        return {
            "success": True,
            "message": "Discovery started in background",
            "anime_url": str(anime_url)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/links/expired")
async def delete_expired():
    """Delete expired links from database"""
    try:
        deleted_count = delete_expired_links()
        return {
            "success": True,
            "message": f"Deleted {deleted_count} expired links",
            "deleted_count": deleted_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

if __name__ == "__main__":
    from config import Config
    uvicorn.run(app, host=Config.API_HOST, port=Config.API_PORT)
