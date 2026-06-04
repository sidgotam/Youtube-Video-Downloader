import sys
import os

# Add the current directory to path just in case
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ui.app import YouTubeDownloaderApp

def main():
    try:
        # Initialize and start the application main event loop
        app = YouTubeDownloaderApp()
        app.mainloop()
    except KeyboardInterrupt:
        print("Application closed by keyboard interrupt.")
        sys.exit(0)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
