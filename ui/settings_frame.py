import os
import customtkinter as ctk
from tkinter import filedialog
from core.config import Config
from core.ffmpeg_helper import FFMpegHelper
from ui.components import CardFrame, Fonts, Theme, FloatingNotification

class SettingsFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        # Grid layout config
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Scrollable container for settings list
        self.scroll_container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_container.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.scroll_container.grid_columnconfigure(0, weight=1)
        
        self.create_general_section()
        self.create_preferences_section()
        self.create_ffmpeg_section()
        self.create_about_section()

    def create_general_section(self):
        # General Settings Title
        lbl = ctk.CTkLabel(self.scroll_container, text="General Settings", font=Fonts.header(), anchor="w")
        lbl.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        
        card = CardFrame(self.scroll_container)
        card.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        card.grid_columnconfigure(0, weight=1)
        
        # Download directory option
        lbl_dir = ctk.CTkLabel(card, text="Default Download Folder", font=Fonts.body_bold(), anchor="w")
        lbl_dir.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 2))
        
        dir_row = ctk.CTkFrame(card, fg_color="transparent")
        dir_row.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 15))
        dir_row.grid_columnconfigure(0, weight=1)
        
        self.dir_entry = ctk.CTkEntry(
            dir_row, 
            font=Fonts.body()
        )
        self.dir_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.dir_entry.insert(0, Config.get("download_dir"))
        self.dir_entry.configure(state="readonly")
        
        btn_browse = ctk.CTkButton(
            dir_row, 
            text="Browse...", 
            width=90,
            font=Fonts.body_bold(),
            fg_color=Theme.get_color("accent"),
            hover_color=Theme.get_color("accent_hover"),
            command=self.browse_directory
        )
        btn_browse.grid(row=0, column=1)

        # Theme Selector option
        theme_row = ctk.CTkFrame(card, fg_color="transparent")
        theme_row.grid(row=2, column=0, sticky="ew", padx=15, pady=(0, 15))
        theme_row.grid_columnconfigure(0, weight=1)
        
        lbl_theme = ctk.CTkLabel(theme_row, text="UI Appearance Mode", font=Fonts.body_bold(), anchor="w")
        lbl_theme.grid(row=0, column=0, sticky="w")
        
        self.theme_option = ctk.CTkOptionMenu(
            theme_row,
            values=["System", "Dark", "Light"],
            font=Fonts.body(),
            dropdown_font=Fonts.body(),
            fg_color=Theme.get_color("accent"),
            button_color=Theme.get_color("accent"),
            button_hover_color=Theme.get_color("accent_hover"),
            command=self.change_theme
        )
        self.theme_option.grid(row=0, column=1)
        self.theme_option.set(Config.get("theme"))

        # Cookie Browser Selector option
        cookie_row = ctk.CTkFrame(card, fg_color="transparent")
        cookie_row.grid(row=3, column=0, sticky="ew", padx=15, pady=(0, 15))
        cookie_row.grid_columnconfigure(0, weight=1)
        
        lbl_cookie = ctk.CTkLabel(cookie_row, text="Import Cookies from Browser (Bypasses 403s)", font=Fonts.body_bold(), anchor="w")
        lbl_cookie.grid(row=0, column=0, sticky="w")
        
        self.cookie_option = ctk.CTkOptionMenu(
            cookie_row,
            values=["None", "Chrome", "Edge", "Firefox", "Opera", "Brave", "Vivaldi", "Safari"],
            font=Fonts.body(),
            dropdown_font=Fonts.body(),
            fg_color=Theme.get_color("accent"),
            button_color=Theme.get_color("accent"),
            button_hover_color=Theme.get_color("accent_hover"),
            command=self.change_cookie_browser
        )
        self.cookie_option.grid(row=0, column=1)
        self.cookie_option.set(Config.get("cookie_browser", "None"))

    def create_preferences_section(self):
        lbl = ctk.CTkLabel(self.scroll_container, text="Download Preferences", font=Fonts.header(), anchor="w")
        lbl.grid(row=2, column=0, sticky="ew", padx=10, pady=(20, 5))
        
        card = CardFrame(self.scroll_container)
        card.grid(row=3, column=0, sticky="ew", padx=10, pady=5)
        card.grid_columnconfigure(0, weight=1)
        
        # Checkbox for metadata embedding
        self.chk_metadata = ctk.CTkCheckBox(
            card,
            text="Embed Video/Audio Metadata",
            font=Fonts.body_bold(),
            checkbox_width=20,
            checkbox_height=20,
            hover_color=Theme.get_color("accent_hover"),
            fg_color=Theme.get_color("accent"),
            command=self.save_preferences
        )
        self.chk_metadata.grid(row=0, column=0, sticky="w", padx=15, pady=15)
        if Config.get("embed_metadata"):
            self.chk_metadata.select()
            
        # Checkbox for thumbnail embedding
        self.chk_thumbnail = ctk.CTkCheckBox(
            card,
            text="Embed Thumbnail Image (Adds album art to MP3s / cover art to MP4s)",
            font=Fonts.body_bold(),
            checkbox_width=20,
            checkbox_height=20,
            hover_color=Theme.get_color("accent_hover"),
            fg_color=Theme.get_color("accent"),
            command=self.save_preferences
        )
        self.chk_thumbnail.grid(row=1, column=0, sticky="w", padx=15, pady=(0, 15))
        if Config.get("embed_thumbnail"):
            self.chk_thumbnail.select()

    def create_ffmpeg_section(self):
        lbl = ctk.CTkLabel(self.scroll_container, text="FFmpeg Core Engine", font=Fonts.header(), anchor="w")
        lbl.grid(row=4, column=0, sticky="ew", padx=10, pady=(20, 5))
        
        self.ffmpeg_card = CardFrame(self.scroll_container)
        self.ffmpeg_card.grid(row=5, column=0, sticky="ew", padx=10, pady=5)
        self.ffmpeg_card.grid_columnconfigure(0, weight=1)
        
        # Ffmpeg Status description
        self.lbl_ffmpeg_status = ctk.CTkLabel(
            self.ffmpeg_card, 
            text="Checking status...", 
            font=Fonts.body_bold(), 
            anchor="w"
        )
        self.lbl_ffmpeg_status.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 2))
        
        self.lbl_ffmpeg_details = ctk.CTkLabel(
            self.ffmpeg_card, 
            text="Ffmpeg is required for merging high quality video and audio streams (1080p+).", 
            font=Fonts.caption(), 
            text_color=Theme.get_color("text_secondary"),
            anchor="w"
        )
        self.lbl_ffmpeg_details.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))
        
        # Download/Verify Button & Progress bar
        action_row = ctk.CTkFrame(self.ffmpeg_card, fg_color="transparent")
        action_row.grid(row=2, column=0, sticky="ew", padx=15, pady=(0, 15))
        action_row.grid_columnconfigure(0, weight=1)
        
        self.ffmpeg_progress = ctk.CTkProgressBar(action_row, height=8, fg_color=Theme.get_color("border"), progress_color=Theme.get_color("accent"))
        self.ffmpeg_progress.grid(row=0, column=0, sticky="ew", padx=(0, 15))
        self.ffmpeg_progress.set(0)
        self.ffmpeg_progress.grid_remove() # Hide progress bar initially
        
        self.btn_ffmpeg = ctk.CTkButton(
            action_row,
            text="Verify / Setup",
            font=Fonts.body_bold(),
            width=120,
            fg_color=Theme.get_color("accent"),
            hover_color=Theme.get_color("accent_hover"),
            command=self.setup_ffmpeg
        )
        self.btn_ffmpeg.grid(row=0, column=1, sticky="e")
        
        self.update_ffmpeg_status_ui()

    def create_about_section(self):
        card = CardFrame(self.scroll_container)
        card.grid(row=6, column=0, sticky="ew", padx=10, pady=(20, 10))
        card.grid_columnconfigure(0, weight=1)
        
        lbl_about = ctk.CTkLabel(
            card,
            text="YouTube Downloader v1.0.0\nCreated using CustomTkinter & yt-dlp.\nSupports up to 4K/8K downloads with high-fidelity audio.",
            font=Fonts.caption(),
            text_color=Theme.get_color("text_secondary"),
            justify="center"
        )
        lbl_about.pack(padx=20, pady=15, fill="both", expand=True)

    def browse_directory(self):
        selected_dir = filedialog.askdirectory(initialdir=Config.get("download_dir"))
        if selected_dir:
            selected_dir = os.path.normpath(selected_dir)
            Config.set("download_dir", selected_dir)
            self.dir_entry.configure(state="normal")
            self.dir_entry.delete(0, "end")
            self.dir_entry.insert(0, selected_dir)
            self.dir_entry.configure(state="readonly")
            FloatingNotification(self.winfo_toplevel(), "Download folder updated!", status="success")

    def change_theme(self, selection):
        Config.set("theme", selection)
        ctk.set_appearance_mode(selection)
        FloatingNotification(self.winfo_toplevel(), f"Theme set to {selection}!", status="success")

    def change_cookie_browser(self, selection):
        Config.set("cookie_browser", selection)
        FloatingNotification(self.winfo_toplevel(), f"Cookie source set to {selection}!", status="success")

    def save_preferences(self):
        Config.set("embed_metadata", bool(self.chk_metadata.get()))
        Config.set("embed_thumbnail", bool(self.chk_thumbnail.get()))
        FloatingNotification(self.winfo_toplevel(), "Preferences saved!", status="success")

    def update_ffmpeg_status_ui(self):
        """Checks ffmpeg availability and updates UI text."""
        available = FFMpegHelper.is_available()
        if available:
            path = FFMpegHelper.get_ffmpeg_path()
            self.lbl_ffmpeg_status.configure(
                text="FFmpeg Engine Status: INSTALLED (Active)",
                text_color=Theme.get_color("success")
            )
            self.lbl_ffmpeg_details.configure(
                text=f"Location: {path}"
            )
            self.btn_ffmpeg.configure(text="Reinstall Setup", state="normal")
            self.ffmpeg_progress.grid_remove()
        else:
            self.lbl_ffmpeg_status.configure(
                text="FFmpeg Engine Status: NOT FOUND",
                text_color=Theme.get_color("accent")
            )
            self.lbl_ffmpeg_details.configure(
                text="Click setup below to download and extract FFmpeg binaries automatically."
            )
            self.btn_ffmpeg.configure(text="Download Setup", state="normal")

    def setup_ffmpeg(self):
        """Triggers the async download of ffmpeg."""
        self.btn_ffmpeg.configure(state="disabled")
        self.ffmpeg_progress.grid()
        self.ffmpeg_progress.set(0)
        
        def progress_cb(percent):
            self.after(0, lambda: self.ffmpeg_progress.set(percent / 100))
            
        def status_cb(message):
            self.after(0, lambda: self.lbl_ffmpeg_details.configure(text=message))
            
        def finish_cb(success):
            def handler():
                self.btn_ffmpeg.configure(state="normal")
                self.update_ffmpeg_status_ui()
                if success:
                    FloatingNotification(self.winfo_toplevel(), "FFmpeg installed successfully!", status="success")
                else:
                    FloatingNotification(self.winfo_toplevel(), "FFmpeg download failed. Try again.", status="error")
            self.after(0, handler)

        FFMpegHelper.start_download_async(
            progress_callback=progress_cb,
            status_callback=status_cb,
            on_finish=finish_cb
        )
