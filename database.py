from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
from config import Config

Base = declarative_base()

class StreamLink(Base):
    __tablename__ = "stream_links"
    
    id = Column(Integer, primary_key=True, index=True)
    episode_url = Column(String, index=True)
    server_name = Column(String)
    stream_url = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    expires_at = Column(DateTime)
    
    def is_expired(self):
        """Check if link is expired"""
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at
    
    def to_dict(self):
        return {
            "id": self.id,
            "episode_url": self.episode_url,
            "server_name": self.server_name,
            "stream_url": self.stream_url,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "is_expired": self.is_expired()
        }

# Create engine
engine = create_engine(Config.DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)

def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def save_stream_links(episode_url, links_data, ttl_hours=6):
    """Save stream links to database with TTL"""
    db = SessionLocal()
    try:
        # Calculate expiration time
        expires_at = datetime.utcnow() + timedelta(hours=ttl_hours)
        
        for link_data in links_data:
            # Check if link already exists
            existing = db.query(StreamLink).filter(
                StreamLink.episode_url == episode_url,
                StreamLink.server_name == link_data["server_name"]
            ).first()
            
            if existing:
                # Update existing
                existing.stream_url = link_data["stream_url"]
                existing.updated_at = datetime.utcnow()
                existing.expires_at = expires_at
            else:
                # Create new
                new_link = StreamLink(
                    episode_url=episode_url,
                    server_name=link_data["server_name"],
                    stream_url=link_data["stream_url"],
                    expires_at=expires_at
                )
                db.add(new_link)
        
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        print(f"Error saving to database: {e}")
        return False
    finally:
        db.close()

def extend_ttl(episode_url, hours=6):
    """Extend TTL for episode links without re-scraping"""
    db = SessionLocal()
    try:
        # Get all links for this episode
        links = db.query(StreamLink).filter(
            StreamLink.episode_url == episode_url
        ).all()
        
        if not links:
            return False
        
        # Extend expiration time
        new_expires_at = datetime.utcnow() + timedelta(hours=hours)
        
        for link in links:
            link.expires_at = new_expires_at
            link.updated_at = datetime.utcnow()
        
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        print(f"Error extending TTL: {e}")
        return False
    finally:
        db.close()

def get_all_links():
    """Get all stream links from database"""
    db = SessionLocal()
    try:
        links = db.query(StreamLink).all()
        return [link.to_dict() for link in links]
    finally:
        db.close()

def get_links_by_episode(episode_url):
    """Get stream links for specific episode"""
    db = SessionLocal()
    try:
        links = db.query(StreamLink).filter(StreamLink.episode_url == episode_url).all()
        return [link.to_dict() for link in links]
    finally:
        db.close()

def delete_expired_links():
    """Delete expired links from database"""
    db = SessionLocal()
    try:
        deleted = db.query(StreamLink).filter(
            StreamLink.expires_at < datetime.utcnow()
        ).delete()
        db.commit()
        return deleted
    except Exception as e:
        db.rollback()
        print(f"Error deleting expired links: {e}")
        return 0
    finally:
        db.close()
