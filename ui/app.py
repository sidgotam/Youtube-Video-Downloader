import customtkinter as ctk
from ui.components import Theme, Fonts, CardFrame
from ui.download_frame import DownloadFrame
from ui.playlist_frame import PlaylistFrame
from ui.history_frame import HistoryFrame
from ui.settings_frame import SettingsFrame
from core.config import Config

class YouTubeDownloaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Configure window settings
        self.title("YouTube Downloader")
        self.geometry("1024x640")
        self.minimum_size = (900, 560)
        self.minsize(*self.minimum_size)
        
        # Set theme from configuration
        theme = Config.get("theme", "Dark")
        ctk.set_appearance_mode(theme)
        ctk.set_default_color_theme("blue") # Standard CTk base theme
        
        # Main layout structure: grid (1 row, 2 cols: Sidebar on left, Content on right)
        self.grid_columnconfigure(0, weight=0) # Sidebar fits content
        self.grid_columnconfigure(1, weight=1) # Content takes rest of space
        self.grid_rowconfigure(0, weight=1)
        
        # Initialize sidebar frame
        self.create_sidebar()
        
        # Initialize content frames container
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.grid(row=0, column=1, sticky="nsew", padx=15, pady=15)
        self.container.grid_columnconfigure(0, weight=1)
        self.container.grid_rowconfigure(0, weight=1)
        
        # Load content views
        self.frames = {}
        
        self.frames["download"] = DownloadFrame(self.container)
        self.frames["playlist"] = PlaylistFrame(self.container)
        self.frames["history"] = HistoryFrame(self.container)
        self.frames["settings"] = SettingsFrame(self.container)
        
        # Grid all frames in the same cell, active frame sits on top
        for frame in self.frames.values():
            frame.grid(row=0, column=0, sticky="nsew")
            
        # Switch to default frame
        self.show_frame("download")

    def create_sidebar(self):
        self.sidebar = ctk.CTkFrame(
            self,
            width=220,
            corner_radius=0,
            fg_color=(Theme.get_color("card"), Theme.get_color("card")),
            border_color=(Theme.get_color("border"), Theme.get_color("border")),
            border_width=1
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1) # Spacer row
        
        # Logo Section
        logo_label = ctk.CTkLabel(
            self.sidebar,
            text="YT DOWNLOADER",
            font=ctk.CTkFont(family="Inter", size=20, weight="bold"),
            text_color=Theme.get_color("accent")
        )
        logo_label.grid(row=0, column=0, padx=20, pady=(30, 10))
        
        lbl_subtitle = ctk.CTkLabel(
            self.sidebar,
            text="High Quality downloader",
            font=Fonts.caption(),
            text_color=Theme.get_color("text_secondary")
        )
        lbl_subtitle.grid(row=1, column=0, padx=20, pady=(0, 30))
        
        # Navigation Buttons
        self.nav_buttons = {}
        
        buttons_info = [
            ("download", "📥  Single Video"),
            ("playlist", "🎶  Playlist"),
            ("history", "📜  Library & History"),
            ("settings", "⚙️  Settings")
        ]
        
        for idx, (frame_name, label) in enumerate(buttons_info):
            btn = ctk.CTkButton(
                self.sidebar,
                text=label,
                font=Fonts.body_bold(),
                height=40,
                corner_radius=8,
                fg_color="transparent",
                text_color=Theme.get_color("text_primary"),
                hover_color=("#E5E5EA", "#2C2C2E"),
                anchor="w",
                command=lambda name=frame_name: self.show_frame(name)
            )
            btn.grid(row=idx + 2, column=0, padx=15, pady=5, sticky="ew")
            self.nav_buttons[frame_name] = btn

    def show_frame(self, frame_name):
        # 1. Update navigation button styles
        for name, btn in self.nav_buttons.items():
            if name == frame_name:
                btn.configure(
                    fg_color=Theme.get_color("accent"),
                    text_color="#FFFFFF",
                    hover_color=Theme.get_color("accent_hover")
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=Theme.get_color("text_primary"),
                    hover_color=("#E5E5EA", "#2C2C2E")
                )
                
        # 2. Lift selected frame
        active_frame = self.frames.get(frame_name)
        if active_frame:
            active_frame.tkraise()
            
            # Special refreshes on active view entry
            if frame_name == "history":
                active_frame.refresh_history()
            elif frame_name == "settings":
                active_frame.update_ffmpeg_status_ui()

    def refresh_history_tab(self):
        """Allows other frames to trigger a history refresh."""
        self.frames["history"].refresh_history()
