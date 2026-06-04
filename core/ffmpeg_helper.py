import os
import shutil
import urllib.request
import zipfile
import tempfile
import threading
from pathlib import Path
from core.config import Config

class FFMpegHelper:
    """Helper to detect, download, and configure FFmpeg static binaries for Windows."""
    
    # Using Gyan.dev stable release URL
    FFMPEG_ZIP_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
    
    @classmethod
    def get_bin_dir(cls):
        """Returns the local bin directory path."""
        # Save to local workspace or app directory
        app_dir = Path(__file__).parent.parent
        bin_dir = app_dir / "bin"
        bin_dir.mkdir(exist_ok=True)
        return bin_dir

    @classmethod
    def get_ffmpeg_path(cls):
        """Checks if ffmpeg is available globally or locally and returns its path (or None). Only returns if matching ffprobe is available."""
        # 1. Check custom path in config
        config_path = Config.get("ffmpeg_path")
        if config_path and os.path.exists(config_path):
            return config_path
            
        # 2. Check system PATH (both must exist globally)
        system_ffmpeg = shutil.which("ffmpeg")
        system_ffprobe = shutil.which("ffprobe")
        if system_ffmpeg and system_ffprobe:
            return system_ffmpeg
            
        # 3. Check local bin directory (both must exist locally)
        bin_dir = cls.get_bin_dir()
        local_ffmpeg = bin_dir / "ffmpeg.exe"
        local_ffprobe = bin_dir / "ffprobe.exe"
        if local_ffmpeg.exists() and local_ffprobe.exists():
            return str(local_ffmpeg)
            
        return None

    @classmethod
    def get_ffprobe_path(cls):
        """Checks if ffprobe is available globally or locally and returns its path (or None). Only returns if matching ffmpeg is available."""
        config_ffmpeg = Config.get("ffmpeg_path")
        if config_ffmpeg and os.path.exists(config_ffmpeg):
            parent_dir = os.path.dirname(config_ffmpeg)
            for name in ["ffprobe", "ffprobe.exe"]:
                probe_path = os.path.join(parent_dir, name)
                if os.path.exists(probe_path):
                    return probe_path
            
        # 2. Check system PATH
        system_ffmpeg = shutil.which("ffmpeg")
        system_ffprobe = shutil.which("ffprobe")
        if system_ffmpeg and system_ffprobe:
            return system_ffprobe
            
        # 3. Check local bin directory
        bin_dir = cls.get_bin_dir()
        local_ffmpeg = bin_dir / "ffmpeg.exe"
        local_ffprobe = bin_dir / "ffprobe.exe"
        if local_ffmpeg.exists() and local_ffprobe.exists():
            return str(local_ffprobe)
            
        return None

    @classmethod
    def is_available(cls):
        """Returns True if both ffmpeg and ffprobe are available."""
        return cls.get_ffmpeg_path() is not None and cls.get_ffprobe_path() is not None

    @classmethod
    def download_ffmpeg(cls, progress_callback=None, status_callback=None):
        """
        Downloads and extracts ffmpeg.exe and ffprobe.exe in a background thread.
        progress_callback: function(percent_downloaded: float)
        status_callback: function(message: str)
        """
        if cls.is_available():
            if status_callback:
                status_callback("FFmpeg is already installed.")
            return True
            
        bin_dir = cls.get_bin_dir()
        
        try:
            if status_callback:
                status_callback("Downloading FFmpeg (approx. 45MB)...")
                
            # Create a temporary file to save the zip
            with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp_file:
                tmp_path = tmp_file.name
                
            # Open URL connection
            req = urllib.request.Request(
                cls.FFMPEG_ZIP_URL, 
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            )
            
            with urllib.request.urlopen(req) as response:
                total_size = int(response.info().get('Content-Length', 0))
                downloaded = 0
                block_size = 1024 * 64 # 64KB
                
                with open(tmp_path, 'wb') as f:
                    while True:
                        buffer = response.read(block_size)
                        if not buffer:
                            break
                        downloaded += len(buffer)
                        f.write(buffer)
                        
                        if total_size > 0 and progress_callback:
                            percent = (downloaded / total_size) * 100
                            progress_callback(percent)
            
            if status_callback:
                status_callback("Extracting FFmpeg binaries...")
                
            # Extract only ffmpeg.exe and ffprobe.exe from the zip file
            extracted_count = 0
            with zipfile.ZipFile(tmp_path, 'r') as zip_ref:
                for file_info in zip_ref.infolist():
                    filename = os.path.basename(file_info.filename)
                    if filename in ["ffmpeg.exe", "ffprobe.exe"]:
                        # Extract this specific file as bytes
                        data = zip_ref.read(file_info.filename)
                        dest_path = bin_dir / filename
                        with open(dest_path, 'wb') as dest_file:
                            dest_file.write(data)
                        extracted_count += 1
                        
            # Clean up the zip file
            try:
                os.unlink(tmp_path)
            except Exception:
                pass
                
            if extracted_count >= 2:
                # Save paths in config
                Config.set("ffmpeg_path", str(bin_dir / "ffmpeg.exe"))
                if status_callback:
                    status_callback("FFmpeg setup completed successfully!")
                return True
            else:
                if status_callback:
                    status_callback("Failed to extract FFmpeg binaries from download.")
                return False
                
        except Exception as e:
            if status_callback:
                status_callback(f"FFmpeg download error: {str(e)}")
            return False

    @classmethod
    def start_download_async(cls, progress_callback=None, status_callback=None, on_finish=None):
        """Starts the download process in a background thread."""
        def worker():
            success = cls.download_ffmpeg(progress_callback, status_callback)
            if on_finish:
                on_finish(success)
                
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        return thread
