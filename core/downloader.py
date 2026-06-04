import os
import threading
import time
import yt_dlp
from pathlib import Path
from core.config import Config
from core.ffmpeg_helper import FFMpegHelper
from core.database import Database

class DownloadCancelled(Exception):
    """Exception raised when a download is cancelled by the user."""
    pass

class YouTubeDownloader:
    """Core engine for wrapping yt-dlp to fetch metadata and download streams."""
    
    def __init__(self):
        self.cancel_event = threading.Event()
        self.current_download_thread = None

    def cancel(self):
        """Signals the active download to stop."""
        self.cancel_event.set()

    @classmethod
    def format_duration(cls, seconds):
        """Converts duration in seconds to a human-readable string (MM:SS or HH:MM:SS)."""
        if not seconds:
            return "0:00"
        seconds = int(seconds)
        mins, secs = divmod(seconds, 60)
        hrs, mins = divmod(mins, 60)
        if hrs > 0:
            return f"{hrs}:{mins:02d}:{secs:02d}"
        return f"{mins}:{secs:02d}"

    @classmethod
    def format_size(cls, bytes_count):
        """Converts bytes to a human-readable size string (KB, MB, GB)."""
        if not bytes_count:
            return "Unknown Size"
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_count < 1024:
                return f"{bytes_count:.2f} {unit}"
            bytes_count /= 1024
        return f"{bytes_count:.2f} PB"

    @classmethod
    def format_speed(cls, bytes_per_sec):
        """Converts bytes per second to a human-readable speed string."""
        if not bytes_per_sec:
            return "0 KB/s"
        speed = float(bytes_per_sec)
        for unit in ['B/s', 'KB/s', 'MB/s', 'GB/s']:
            if speed < 1024:
                return f"{speed:.1f} {unit}"
            speed /= 1024
        return f"{speed:.1f} MB/s"

    @classmethod
    def format_views(cls, view_count):
        """Format view count into a readable form (e.g. 1.2M, 500K)."""
        if not view_count:
            return "0 views"
        views = int(view_count)
        if views >= 1_000_000:
            return f"{views / 1_000_000:.1f}M views"
        elif views >= 1_000:
            return f"{views / 1_000:.1f}K views"
        return f"{views} views"

    def fetch_metadata(self, url):
        """
        Fetches video or playlist metadata.
        Returns a dictionary containing video info or playlist entries.
        """
        self.cancel_event.clear()
        
        ydl_opts = {
            'extract_flat': 'in_playlist',
            'skip_download': True,
            'quiet': True,
            'no_warnings': True,
            'extractor_args': {
                'youtube': {
                    'player_client': ['default', '-android_sdkless']
                }
            }
        }
        
        # Configure browser cookies if enabled
        cookie_browser = Config.get("cookie_browser", "None")
        if cookie_browser and cookie_browser != "None":
            ydl_opts['cookiesfrombrowser'] = (cookie_browser.lower(),)
            
        # Configure ffmpeg for metadata scraping if available
        ffmpeg_path = FFMpegHelper.get_ffmpeg_path()
        if ffmpeg_path:
            ydl_opts['ffmpeg_location'] = ffmpeg_path

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            try:
                info = ydl.extract_info(url, download=False)
            except Exception as e:
                raise Exception(f"Failed to fetch metadata: {str(e)}")

        if not info:
            raise Exception("No video data found.")

        # Check if it is a playlist
        is_playlist = info.get('_type') == 'playlist' or 'entries' in info
        
        if is_playlist:
            entries = []
            for entry in info.get('entries', []):
                if not entry:
                    continue
                entries.append({
                    'id': entry.get('id'),
                    'url': entry.get('url') or entry.get('webpage_url') or f"https://www.youtube.com/watch?v={entry.get('id')}",
                    'title': entry.get('title', 'Unknown Title'),
                    'uploader': entry.get('uploader') or entry.get('channel') or 'Unknown Channel',
                    'duration': entry.get('duration'),
                    'duration_str': self.format_duration(entry.get('duration')),
                    'thumbnail': entry.get('thumbnail') or (f"https://img.youtube.com/vi/{entry.get('id')}/0.jpg" if entry.get('id') else None),
                })
            
            return {
                'type': 'playlist',
                'id': info.get('id'),
                'title': info.get('title', 'Unknown Playlist'),
                'uploader': info.get('uploader') or info.get('channel') or 'Unknown Creator',
                'entries': entries,
                'thumbnail': info.get('thumbnail') or (entries[0]['thumbnail'] if entries else None),
                'video_count': len(entries),
                'playlist_url': url
            }
        else:
            # Parse available formats for single video resolution choices
            formats = info.get('formats', [])
            available_resolutions = set()
            
            # Map standard resolutions
            for f in formats:
                height = f.get('height')
                # Filter for standard heights, and ignore video-only format duplicates unless they are high res
                if height and height in [144, 240, 360, 480, 720, 1080, 1440, 2160]:
                    available_resolutions.add(height)
            
            sorted_resolutions = sorted(list(available_resolutions), reverse=True)
            res_labels = []
            for h in sorted_resolutions:
                if h == 2160:
                    res_labels.append(("4K (2160p)", "2160"))
                elif h == 1440:
                    res_labels.append(("2K (1440p)", "1440"))
                elif h == 1080:
                    res_labels.append(("Full HD (1080p)", "1080"))
                elif h == 720:
                    res_labels.append(("HD (720p)", "720"))
                else:
                    res_labels.append((f"{h}p", str(h)))
            
            # Ensure we always have at least 720p or Best if none recognized
            if not res_labels:
                res_labels.append(("Best Quality", "best"))
            
            return {
                'type': 'video',
                'id': info.get('id'),
                'title': info.get('title', 'Unknown Title'),
                'uploader': info.get('uploader') or info.get('channel') or 'Unknown Channel',
                'duration': info.get('duration'),
                'duration_str': self.format_duration(info.get('duration')),
                'views': info.get('view_count'),
                'views_str': self.format_views(info.get('view_count')),
                'thumbnail': info.get('thumbnail') or f"https://img.youtube.com/vi/{info.get('id')}/0.jpg",
                'resolutions': res_labels,
                'video_url': url
            }

    def download_video(self, url, option, callback=None):
        """
        Performs the download operation for a video.
        option: dict containing keys:
            - 'type': 'video' or 'audio'
            - 'resolution': e.g., '1080', '720' (for video)
            - 'audio_format': e.g., 'mp3', 'm4a' (for audio)
            - 'audio_quality': e.g., '320', '192' (for audio bitrates)
            - 'download_dir': target directory path
        """
        self.cancel_event.clear()
        
        download_dir = option.get('download_dir') or Config.get('download_dir')
        file_type = option.get('type', 'video')
        
        # Build yt-dlp configurations
        ydl_opts = {
            'outtmpl': os.path.join(download_dir, '%(title)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'extractor_args': {
                'youtube': {
                    'player_client': ['default', '-android_sdkless']
                }
            }
        }
        
        # Configure browser cookies if enabled
        cookie_browser = Config.get("cookie_browser", "None")
        if cookie_browser and cookie_browser != "None":
            ydl_opts['cookiesfrombrowser'] = (cookie_browser.lower(),)
            
        # Configure ffmpeg path if it exists
        ffmpeg_path = FFMpegHelper.get_ffmpeg_path()
        if ffmpeg_path:
            ydl_opts['ffmpeg_location'] = ffmpeg_path
            
        # Add metadata & thumbnail embedding postprocessors if checked
        postprocessors = []
        if Config.get('embed_metadata'):
            postprocessors.append({'key': 'FFmpegMetadata'})
            
        if file_type == 'audio':
            audio_format = option.get('audio_format', 'mp3')
            audio_quality = option.get('audio_quality', '320')
            ydl_opts['format'] = 'bestaudio/best'
            
            postprocessors.append({
                'key': 'FFmpegExtractAudio',
                'preferredcodec': audio_format,
                'preferredquality': audio_quality,
            })
            
            if Config.get('embed_thumbnail') and audio_format in ['mp3', 'm4a']:
                postprocessors.append({'key': 'FFmpegEmbedThumbnail'})
                ydl_opts['writethumbnail'] = True
        else:
            # Video configuration
            resolution = option.get('resolution', 'best')
            
            if resolution == 'best':
                ydl_opts['format'] = 'bestvideo+bestaudio/best'
            else:
                # Select best video matching resolution and merge with best audio
                ydl_opts['format'] = f'bestvideo[height<={resolution}]+bestaudio/best[height<={resolution}]/best'
                
            if Config.get('embed_thumbnail'):
                # For video files, we can also embed thumbnails in standard containers (mp4/mkv)
                postprocessors.append({'key': 'EmbedThumbnail'})
                ydl_opts['writethumbnail'] = True

        if postprocessors:
            ydl_opts['postprocessors'] = postprocessors

        # Progress hooks
        last_progress_time = [0.0]
        
        def progress_hook(d):
            if self.cancel_event.is_set():
                raise DownloadCancelled("Download aborted by the user.")
                
            status = d.get('status')
            if status == 'downloading':
                # Throttle progress reporting to ~10 updates per second for UI smoothness
                current_time = time.time()
                if current_time - last_progress_time[0] < 0.1:
                    return
                last_progress_time[0] = current_time
                
                total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
                downloaded_bytes = d.get('downloaded_bytes', 0)
                
                percent = 0.0
                if total_bytes > 0:
                    percent = (downloaded_bytes / total_bytes) * 100
                elif d.get('percent') is not None:
                    percent = d['percent']
                    
                speed = d.get('speed', 0)
                eta = d.get('eta', 0)
                
                if callback:
                    callback({
                        'status': 'downloading',
                        'percent': percent,
                        'speed': self.format_speed(speed),
                        'eta': f"{eta}s" if eta else "Calculating...",
                        'downloaded': self.format_size(downloaded_bytes),
                        'total': self.format_size(total_bytes) if total_bytes else "Unknown Size"
                    })
                    
            elif status == 'finished':
                if callback:
                    callback({
                        'status': 'merging',
                        'percent': 100.0,
                        'speed': '0 KB/s',
                        'eta': '0s',
                        'downloaded': self.format_size(d.get('total_bytes', 0)),
                        'total': self.format_size(d.get('total_bytes', 0))
                    })

        ydl_opts['progress_hooks'] = [progress_hook]

        # Start downloading
        try:
            # We first run extract_info to log the metadata, including title and actual file path
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                
                # Fetch final path
                filename = ydl.prepare_filename(info)
                # If extraction post-processor altered the extension (e.g. video to audio mp3)
                if file_type == 'audio':
                    base_path, _ = os.path.splitext(filename)
                    final_path = f"{base_path}.{option.get('audio_format', 'mp3')}"
                else:
                    final_path = filename
                
                # Check if it was renamed by postprocessor/merging
                if not os.path.exists(final_path):
                    # Fallback to scanning dir for file with same base name
                    base_path, _ = os.path.splitext(filename)
                    # Try other common extensions
                    for ext in ['.mp4', '.mkv', '.webm', '.mp3', '.m4a', '.wav']:
                        if os.path.exists(f"{base_path}{ext}"):
                            final_path = f"{base_path}{ext}"
                            break

                # Get file size
                file_size_bytes = 0
                if os.path.exists(final_path):
                    file_size_bytes = os.path.getsize(final_path)
                file_size_str = self.format_size(file_size_bytes)
                
                # Log to DB
                title = info.get('title', 'Unknown Title')
                channel = info.get('uploader') or info.get('channel') or 'Unknown Channel'
                duration = self.format_duration(info.get('duration'))
                thumbnail_url = info.get('thumbnail') or f"https://img.youtube.com/vi/{info.get('id')}/0.jpg"
                resolution = option.get('resolution') if file_type == 'video' else f"{option.get('audio_format', 'mp3').upper()} {option.get('audio_quality', '320')}k"
                
                Database.add_download(
                    title=title,
                    channel=channel,
                    duration=duration,
                    thumbnail_url=thumbnail_url,
                    download_path=final_path,
                    resolution=resolution,
                    file_size=file_size_str,
                    file_type=file_type
                )
                
                if callback:
                    callback({
                        'status': 'completed',
                        'percent': 100.0,
                        'file_path': final_path
                    })
                return True
                
        except DownloadCancelled as ce:
            # Clean up partial downloads or temporary files if needed (yt-dlp cleans up automatically)
            if callback:
                callback({
                    'status': 'cancelled',
                    'message': str(ce)
                })
            return False
            
        except Exception as e:
            if self.cancel_event.is_set():
                if callback:
                    callback({
                        'status': 'cancelled',
                        'message': 'Download Cancelled.'
                    })
            else:
                if callback:
                    callback({
                        'status': 'error',
                        'message': str(e)
                    })
            return False

    def start_download_async(self, url, option, callback=None):
        """Starts download video in a background thread and returns the thread object."""
        thread = threading.Thread(
            target=self.download_video, 
            args=(url, option, callback),
            daemon=True
        )
        thread.start()
        self.current_download_thread = thread
        return thread
