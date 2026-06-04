import sqlite3
import os
from datetime import datetime

class Database:
    """Manages an SQLite database for keeping track of downloaded videos."""
    
    DB_FILE = os.path.join(os.path.expanduser("~"), ".yt_downloader_history.db")
    
    @classmethod
    def get_connection(cls):
        conn = sqlite3.connect(cls.DB_FILE)
        conn.row_factory = sqlite3.Row
        return conn

    @classmethod
    def initialize(cls):
        """Creates the history table if it doesn't exist."""
        with cls.get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS downloads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    channel TEXT,
                    duration TEXT,
                    thumbnail_url TEXT,
                    download_path TEXT NOT NULL,
                    resolution TEXT,
                    file_size TEXT,
                    file_type TEXT, -- 'video' or 'audio'
                    timestamp TEXT NOT NULL
                )
            """)
            conn.commit()

    @classmethod
    def add_download(cls, title, channel, duration, thumbnail_url, download_path, resolution, file_size, file_type):
        """Adds a completed download record to the database."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with cls.get_connection() as conn:
            conn.execute("""
                INSERT INTO downloads (
                    title, channel, duration, thumbnail_url, download_path, resolution, file_size, file_type, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (title, channel, duration, thumbnail_url, download_path, resolution, file_size, file_type, timestamp))
            conn.commit()

    @classmethod
    def get_downloads(cls):
        """Returns all downloads ordered by timestamp descending."""
        with cls.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM downloads ORDER BY timestamp DESC")
            return [dict(row) for row in cursor.fetchall()]

    @classmethod
    def delete_download(cls, download_id):
        """Deletes a download record by ID."""
        with cls.get_connection() as conn:
            conn.execute("DELETE FROM downloads WHERE id = ?", (download_id,))
            conn.commit()

    @classmethod
    def clear_history(cls):
        """Clears all download history."""
        with cls.get_connection() as conn:
            conn.execute("DELETE FROM downloads")
            conn.commit()

# Initialize on import
Database.initialize()
