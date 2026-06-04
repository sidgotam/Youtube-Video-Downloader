import os
import json
from pathlib import Path

class Config:
    CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".yt_downloader_config.json")
    
    DEFAULT_SETTINGS = {
        "download_dir": os.path.join(os.path.expanduser("~"), "Downloads"),
        "theme": "Dark",          # "Dark", "Light", "System"
        "accent_color": "red",    # CustomTkinter supports "blue", "green", "dark-blue" or a path to a json theme. We can use "blue" or standard theme, and style widgets with custom colors
        "ffmpeg_path": "",        # Auto-detected or downloaded locally
        "auto_download_ffmpeg": True,
        "preferred_quality": "bestvideo+bestaudio/best",
        "embed_metadata": True,
        "embed_thumbnail": True,
        "cookie_browser": "None"
    }
    
    _settings = {}
    
    @classmethod
    def load(cls):
        """Loads configuration from JSON file. Falls back to default settings if file doesn't exist."""
        if not os.path.exists(cls.CONFIG_FILE):
            cls._settings = cls.DEFAULT_SETTINGS.copy()
            cls.save()
            return cls._settings
            
        try:
            with open(cls.CONFIG_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Merge with default settings to handle keys added in newer versions
                cls._settings = cls.DEFAULT_SETTINGS.copy()
                cls._settings.update(data)
        except Exception:
            cls._settings = cls.DEFAULT_SETTINGS.copy()
            
        # Ensure download directory exists
        try:
            os.makedirs(cls._settings["download_dir"], exist_ok=True)
        except Exception:
            cls._settings["download_dir"] = os.path.join(os.path.expanduser("~"), "Downloads")
            
        return cls._settings

    @classmethod
    def get(cls, key, default=None):
        if not cls._settings:
            cls.load()
        return cls._settings.get(key, default)

    @classmethod
    def set(cls, key, value):
        if not cls._settings:
            cls.load()
        cls._settings[key] = value
        cls.save()

    @classmethod
    def save(cls):
        try:
            with open(cls.CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(cls._settings, f, indent=4)
        except Exception as e:
            print(f"Error saving configuration: {e}")

# Initial load
Config.load()
