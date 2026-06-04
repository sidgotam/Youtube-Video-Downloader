import sys
import os

# Add main project directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.downloader import YouTubeDownloader
from core.ffmpeg_helper import FFMpegHelper
from core.config import Config

def test_metadata_extraction():
    print("--- Testing Metadata Extraction ---")
    downloader = YouTubeDownloader()
    
    # Standard YouTube video: Big Buck Bunny trailer (free licensing / short)
    test_url = "https://www.youtube.com/watch?v=aqz-KE-bpKQ"
    
    print(f"Fetching metadata for: {test_url}...")
    try:
        data = downloader.fetch_metadata(test_url)
        print("Success!")
        print(f"Title: {data.get('title')}")
        print(f"Uploader/Channel: {data.get('uploader')}")
        print(f"Duration: {data.get('duration_str')} ({data.get('duration')} seconds)")
        print(f"Views: {data.get('views_str')} ({data.get('views')})")
        print(f"Thumbnail URL: {data.get('thumbnail')}")
        print("Available Resolutions:")
        for lbl, val in data.get('resolutions', []):
            print(f"  - {lbl} (code: {val})")
            
        assert data.get('type') == 'video', "Parsed type should be 'video'"
        assert data.get('title') is not None, "Title should not be empty"
        assert len(data.get('resolutions', [])) > 0, "Should extract at least one resolution"
        print("Metadata test PASSED!\n")
        return True
    except Exception as e:
        print(f"Metadata test FAILED: {str(e)}\n")
        return False

def test_ffmpeg_check():
    print("--- Testing FFmpeg Status ---")
    installed = FFMpegHelper.is_available()
    print(f"FFmpeg installed globally/locally: {installed}")
    print(f"FFmpeg path: {FFMpegHelper.get_ffmpeg_path()}")
    print(f"FFprobe path: {FFMpegHelper.get_ffprobe_path()}")
    print("FFmpeg check completed.\n")
    return True

if __name__ == "__main__":
    print("Starting automated unit tests...")
    meta_ok = test_metadata_extraction()
    ffmpeg_ok = test_ffmpeg_check()
    
    if meta_ok and ffmpeg_ok:
        print("All automated tests completed successfully!")
        sys.exit(0)
    else:
        print("Some tests failed.")
        sys.exit(1)
