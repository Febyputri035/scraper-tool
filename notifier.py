import os
from datetime import datetime
from typing import Optional

class Notifier:
    def __init__(self):
        self.log_file = "scraper_alerts.log"
        
        # Notification settings (bisa dikembangkan untuk email, telegram, dll)
        self.enable_console = True
        self.enable_file = True
        self.enable_telegram = False  # TODO: implement
        self.enable_email = False     # TODO: implement
    
    def log_to_file(self, message: str, level: str = "INFO"):
        """Log message to file"""
        if not self.enable_file:
            return
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{level}] {message}\n"
        
        try:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(log_entry)
        except Exception as e:
            print(f"Failed to write log: {e}")
    
    def alert(self, message: str, level: str = "WARNING"):
        """Send alert notification"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        alert_msg = f"[{timestamp}] [{level}] {message}"
        
        # Console notification
        if self.enable_console:
            print(f"\n{'='*60}")
            print(f"🚨 ALERT: {alert_msg}")
            print(f"{'='*60}\n")
        
        # File log
        self.log_to_file(message, level)
        
        # TODO: Add telegram notification
        # if self.enable_telegram:
        #     self.send_telegram(alert_msg)
        
        # TODO: Add email notification
        # if self.enable_email:
        #     self.send_email(alert_msg)
    
    def success(self, message: str):
        """Log success message"""
        self.log_to_file(message, "SUCCESS")
        if self.enable_console:
            print(f"✓ {message}")
    
    def error(self, message: str):
        """Log error message"""
        self.log_to_file(message, "ERROR")
        self.alert(message, "ERROR")
    
    def warning(self, message: str):
        """Log warning message"""
        self.log_to_file(message, "WARNING")
        if self.enable_console:
            print(f"⚠ {message}")
    
    def info(self, message: str):
        """Log info message"""
        self.log_to_file(message, "INFO")
        if self.enable_console:
            print(f"ℹ {message}")
    
    # TODO: Implement telegram notification
    def send_telegram(self, message: str):
        """Send notification via Telegram"""
        # Requires: pip install python-telegram-bot
        # Implementation:
        # - Set TELEGRAM_BOT_TOKEN in .env
        # - Set TELEGRAM_CHAT_ID in .env
        # - Use telegram bot API to send message
        pass
    
    # TODO: Implement email notification
    def send_email(self, message: str):
        """Send notification via Email"""
        # Requires: smtplib (built-in)
        # Implementation:
        # - Set EMAIL_HOST, EMAIL_PORT, EMAIL_USER, EMAIL_PASS in .env
        # - Use smtplib to send email
        pass

# Global notifier instance
notifier = Notifier()

if __name__ == "__main__":
    # Test notifications
    notifier.info("Test info message")
    notifier.success("Test success message")
    notifier.warning("Test warning message")
    notifier.error("Test error message")
    notifier.alert("Test alert message")
