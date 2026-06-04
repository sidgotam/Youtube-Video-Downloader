import os
import threading
import customtkinter as ctk
from core.config import Config
from core.downloader import YouTubeDownloader
from core.ffmpeg_helper import FFMpegHelper
from ui.components import CardFrame, Fonts, Theme, AsyncImageLabel, FloatingNotification

class DownloadFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        # Grid layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Core State
        self.downloader = YouTubeDownloader()
        self.video_data = None
        self.is_downloading = False
        
        # 1. URL input bar
        self.create_url_section()
        
        # 2. Dynamic content wrapper
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        self.content_frame.grid_columnconfigure(0, weight=1)
        
        self.show_empty_state()

    def show_empty_state(self):
        # Clear existing content
        for w in self.content_frame.winfo_children():
            w.destroy()
            
        self.placeholder_lbl = ctk.CTkLabel(
            self.content_frame,
            text="Enter a YouTube URL and click 'Analyze' to begin.",
            font=Fonts.subheader(),
            text_color=Theme.get_color("text_secondary")
        )
        self.placeholder_lbl.pack(expand=True, pady=100)

    def create_url_section(self):
        card = CardFrame(self)
        card.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        card.grid_columnconfigure(0, weight=1)
        
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.grid(row=0, column=0, sticky="ew", padx=15, pady=15)
        row.grid_columnconfigure(0, weight=1)
        
        self.url_entry = ctk.CTkEntry(
            row,
            placeholder_text="Enter YouTube Video URL (e.g., https://www.youtube.com/watch?v=...)",
            font=Fonts.body()
        )
        self.url_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        btn_paste = ctk.CTkButton(
            row,
            text="📋 Paste",
            width=80,
            font=Fonts.body_bold(),
            fg_color=Theme.get_color("border"),
            text_color=Theme.get_color("text_primary"),
            hover_color=Theme.get_color("card"),
            command=self.paste_url
        )
        btn_paste.grid(row=0, column=1, padx=(0, 5))
        
        self.btn_analyze = ctk.CTkButton(
            row,
            text="Analyze",
            width=100,
            font=Fonts.body_bold(),
            fg_color=Theme.get_color("accent"),
            hover_color=Theme.get_color("accent_hover"),
            command=self.start_analyze
        )
        self.btn_analyze.grid(row=0, column=2)

    def paste_url(self):
        try:
            clipboard = self.clipboard_get()
            self.url_entry.delete(0, "end")
            self.url_entry.insert(0, clipboard)
        except Exception:
            pass

    def start_analyze(self):
        url = self.url_entry.get().strip()
        if not url:
            FloatingNotification(self.winfo_toplevel(), "Please enter a valid URL.", status="error")
            return
            
        self.btn_analyze.configure(state="disabled", text="Analyzing...")
        
        # Show fetching status
        for w in self.content_frame.winfo_children():
            w.destroy()
        lbl = ctk.CTkLabel(
            self.content_frame, 
            text="Connecting to YouTube and fetching metadata...", 
            font=Fonts.subheader()
        )
        lbl.pack(pady=100)
        
        def worker():
            try:
                data = self.downloader.fetch_metadata(url)
                if data.get('type') != 'video':
                    raise Exception("Provided URL is a playlist link. Try the Playlist tab.")
                self.after(0, lambda: self.on_analyze_success(data))
            except Exception as e:
                self.after(0, lambda: self.on_analyze_failed(str(e)))
                
        threading.Thread(target=worker, daemon=True).start()

    def on_analyze_success(self, data):
        self.btn_analyze.configure(state="normal", text="Analyze")
        self.video_data = data
        
        # Clear content and build detail frames
        for w in self.content_frame.winfo_children():
            w.destroy()
            
        # Grid layout for content frame (split Left / Right)
        self.content_frame.grid_columnconfigure(0, weight=1) # info card
        self.content_frame.grid_columnconfigure(1, weight=1) # settings & actions
        
        # --- LEFT SIDE: Video Info Card ---
        info_card = CardFrame(self.content_frame)
        info_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=10)
        info_card.grid_columnconfigure(0, weight=1)
        
        # Async Thumbnail Image Label (High Resolution scale)
        self.thumb_label = AsyncImageLabel(info_card, width=280, height=158, corner_radius=8)
        self.thumb_label.grid(row=0, column=0, padx=15, pady=15)
        self.thumb_label.set_image_from_url(data['thumbnail'])
        
        # Title Label
        lbl_title = ctk.CTkLabel(
            info_card, 
            text=data['title'], 
            font=Fonts.header(), 
            anchor="w",
            wraplength=320,
            justify="left"
        )
        lbl_title.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
        
        # Channel & duration details
        details_text = f"👤 {data['uploader']}      ⏱️ {data['duration_str']}      👁️ {data['views_str']}"
        lbl_details = ctk.CTkLabel(
            info_card, 
            text=details_text, 
            font=Fonts.body_bold(), 
            text_color=Theme.get_color("text_secondary"),
            anchor="w"
        )
        lbl_details.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 15))

        # --- RIGHT SIDE: Download Settings Card ---
        self.settings_card = CardFrame(self.content_frame)
        self.settings_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=10)
        self.settings_card.grid_columnconfigure(0, weight=1)
        
        # Title header
        lbl_set_title = ctk.CTkLabel(self.settings_card, text="Download Options", font=Fonts.header(), anchor="w")
        lbl_set_title.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 5))
        
        # Segment button for choosing Video vs Audio
        self.tab_select = ctk.CTkSegmentedButton(
            self.settings_card,
            values=["Video", "Audio"],
            font=Fonts.body_bold(),
            selected_color=Theme.get_color("accent"),
            selected_hover_color=Theme.get_color("accent_hover"),
            command=self.toggle_download_type
        )
        self.tab_select.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 20))
        self.tab_select.set("Video")
        
        # --- Quality Dropdown Layouts ---
        # Video Resolution selection
        self.res_lbl = ctk.CTkLabel(self.settings_card, text="Select Resolution Quality", font=Fonts.body_bold(), anchor="w")
        self.res_lbl.grid(row=2, column=0, sticky="w", padx=20, pady=(0, 2))
        
        res_values = [lbl for lbl, code in data['resolutions']]
        self.res_opt = ctk.CTkOptionMenu(
            self.settings_card,
            values=res_values,
            font=Fonts.body(),
            dropdown_font=Fonts.body(),
            fg_color=Theme.get_color("accent"),
            button_color=Theme.get_color("accent"),
            button_hover_color=Theme.get_color("accent_hover")
        )
        self.res_opt.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 20))
        # Default select the first element (which is the highest resolution parsed)
        if res_values:
            self.res_opt.set(res_values[0])
            
        # Audio Quality selection
        self.audio_lbl = ctk.CTkLabel(self.settings_card, text="Select Audio Quality", font=Fonts.body_bold(), anchor="w")
        self.audio_lbl.grid(row=4, column=0, sticky="w", padx=20, pady=(0, 2))
        self.audio_lbl.grid_remove() # Hidden initially
        
        self.audio_opt = ctk.CTkOptionMenu(
            self.settings_card,
            values=["MP3 (320kbps) - High Fidelity", "MP3 (256kbps)", "MP3 (128kbps)", "M4A (High Quality)", "WAV (Lossless Archive)"],
            font=Fonts.body(),
            dropdown_font=Fonts.body(),
            fg_color=Theme.get_color("accent"),
            button_color=Theme.get_color("accent"),
            button_hover_color=Theme.get_color("accent_hover")
        )
        self.audio_opt.grid(row=5, column=0, sticky="ew", padx=20, pady=(0, 20))
        self.audio_opt.grid_remove()
        
        # Warning about FFMPEG if user selects high quality
        self.lbl_ffmpeg_warning = ctk.CTkLabel(
            self.settings_card,
            text="⚠️ Setup FFmpeg in Settings to download 1080p+ with audio.",
            font=Fonts.caption(),
            text_color="#F39C12",
            anchor="w"
        )
        self.lbl_ffmpeg_warning.grid(row=6, column=0, sticky="ew", padx=20, pady=(0, 10))
        if FFMpegHelper.is_available():
            self.lbl_ffmpeg_warning.grid_remove() # Hide warning if ffmpeg exists

        # --- Progress Indicators Layout (Dynamic hide/show) ---
        self.progress_container = ctk.CTkFrame(self.settings_card, fg_color="transparent")
        self.progress_container.grid(row=7, column=0, sticky="ew", padx=20, pady=(0, 20))
        self.progress_container.grid_columnconfigure(0, weight=1)
        self.progress_container.grid_remove() # Hide progress initially

        self.progress_bar = ctk.CTkProgressBar(
            self.progress_container, 
            height=10, 
            fg_color=Theme.get_color("border"), 
            progress_color=Theme.get_color("accent")
        )
        self.progress_bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.progress_bar.set(0)

        self.lbl_speed = ctk.CTkLabel(self.progress_container, text="Speed: 0 KB/s", font=Fonts.caption(), anchor="w")
        self.lbl_speed.grid(row=1, column=0, sticky="w")
        
        self.lbl_eta = ctk.CTkLabel(self.progress_container, text="ETA: --s", font=Fonts.caption(), anchor="e")
        self.lbl_eta.grid(row=1, column=0, sticky="e")
        
        self.lbl_progress_bytes = ctk.CTkLabel(self.progress_container, text="Downloaded: 0 MB / 0 MB", font=Fonts.caption(), anchor="w")
        self.lbl_progress_bytes.grid(row=2, column=0, sticky="ew", pady=(4, 0))

        # Action Buttons row
        self.btn_row = ctk.CTkFrame(self.settings_card, fg_color="transparent")
        self.btn_row.grid(row=8, column=0, sticky="ew", padx=20, pady=(0, 20))
        self.btn_row.grid_columnconfigure(0, weight=1)
        
        self.btn_action = ctk.CTkButton(
            self.btn_row,
            text="Download Video",
            font=Fonts.body_bold(),
            height=40,
            fg_color=Theme.get_color("accent"),
            hover_color=Theme.get_color("accent_hover"),
            command=self.handle_action
        )
        self.btn_action.grid(row=0, column=0, sticky="ew")
        
        # Finished helper buttons (Open file / Folder)
        self.finish_row = ctk.CTkFrame(self.settings_card, fg_color="transparent")
        self.finish_row.grid(row=9, column=0, sticky="ew", padx=20, pady=(0, 20))
        self.finish_row.grid_columnconfigure(0, weight=1)
        self.finish_row.grid_columnconfigure(1, weight=1)
        
        self.btn_play = ctk.CTkButton(
            self.finish_row,
            text="▶ Play File",
            font=Fonts.body_bold(),
            fg_color=Theme.get_color("success"),
            hover_color="#258537",
            command=self.play_downloaded_file
        )
        self.btn_play.grid(row=0, column=0, padx=(0, 5), sticky="ew")
        
        self.btn_folder = ctk.CTkButton(
            self.finish_row,
            text="📂 Open Folder",
            font=Fonts.body_bold(),
            fg_color=Theme.get_color("info"),
            hover_color="#0756B3",
            command=self.open_downloaded_folder
        )
        self.btn_folder.grid(row=0, column=1, padx=(5, 0), sticky="ew")
        self.finish_row.grid_remove() # Hide finished helpers initially
        
        self.downloaded_file_path = None

    def on_analyze_failed(self, error):
        self.btn_analyze.configure(state="normal", text="Analyze")
        self.show_empty_state()
        self.placeholder_lbl.configure(text=f"Error: {error}")
        FloatingNotification(self.winfo_toplevel(), error, status="error")

    def toggle_download_type(self, selection):
        if selection == "Video":
            self.audio_lbl.grid_remove()
            self.audio_opt.grid_remove()
            self.res_lbl.grid()
            self.res_opt.grid()
            self.btn_action.configure(text="Download Video")
            
            # Show ffmpeg warning if needed
            if not FFMpegHelper.is_available():
                self.lbl_ffmpeg_warning.grid()
        else:
            self.res_lbl.grid_remove()
            self.res_opt.grid_remove()
            self.audio_lbl.grid()
            self.audio_opt.grid()
            self.btn_action.configure(text="Download Audio")
            
            self.lbl_ffmpeg_warning.grid_remove()

    def handle_action(self):
        if self.is_downloading:
            # Abort action
            self.downloader.cancel()
            self.btn_action.configure(text="Cancelling...", state="disabled")
            return
            
        # Start download
        self.is_downloading = True
        self.downloaded_file_path = None
        self.url_entry.configure(state="disabled")
        self.btn_analyze.configure(state="disabled")
        self.btn_action.configure(text="🛑 Cancel Download", fg_color="#C0392B", hover_color="#922B21")
        self.finish_row.grid_remove()
        
        # Build options dictionary
        option = {
            'type': self.tab_select.get().lower(),
            'download_dir': Config.get("download_dir")
        }
        
        if option['type'] == 'video':
            # Map selected label to code
            selected_lbl = self.res_opt.get()
            selected_code = "best"
            for lbl, code in self.video_data['resolutions']:
                if lbl == selected_lbl:
                    selected_code = code
                    break
            option['resolution'] = selected_code
        else:
            # Audio bitrate
            audio_lbl = self.audio_opt.get()
            if "MP3 (320kbps)" in audio_lbl:
                option['audio_format'] = 'mp3'
                option['audio_quality'] = '320'
            elif "MP3 (256kbps)" in audio_lbl:
                option['audio_format'] = 'mp3'
                option['audio_quality'] = '256'
            elif "MP3 (128kbps)" in audio_lbl:
                option['audio_format'] = 'mp3'
                option['audio_quality'] = '128'
            elif "M4A" in audio_lbl:
                option['audio_format'] = 'm4a'
                option['audio_quality'] = '192'
            else: # WAV
                option['audio_format'] = 'wav'
                option['audio_quality'] = '320'

        # Show progress container
        self.progress_container.grid()
        self.progress_bar.set(0)
        self.lbl_speed.configure(text="Connecting to server...")
        self.lbl_eta.configure(text="")
        self.lbl_progress_bytes.configure(text="")

        def progress_callback(data):
            self.after(0, lambda: self.update_progress_ui(data))

        # Start thread
        self.downloader.start_download_async(
            self.video_data['video_url'],
            option,
            progress_callback
        )

    def update_progress_ui(self, data):
        status = data.get('status')
        if status == 'downloading':
            percent = data.get('percent', 0.0)
            self.progress_bar.set(percent / 100.0)
            self.lbl_speed.configure(text=f"Speed: {data.get('speed')}")
            self.lbl_eta.configure(text=f"ETA: {data.get('eta')}")
            self.lbl_progress_bytes.configure(text=f"Downloaded: {data.get('downloaded')} / {data.get('total')}")
            
        elif status == 'merging':
            self.progress_bar.set(1.0)
            self.lbl_speed.configure(text="Engine:")
            self.lbl_eta.configure(text="Merging tracks...")
            self.lbl_progress_bytes.configure(text="Combining high quality audio and video streams using FFmpeg...")
            
        elif status == 'completed':
            self.is_downloading = False
            self.downloaded_file_path = data.get('file_path')
            
            # Reset action buttons
            self.btn_action.configure(
                text="Download Again", 
                fg_color=Theme.get_color("accent"), 
                hover_color=Theme.get_color("accent_hover"),
                state="normal"
            )
            self.url_entry.configure(state="normal")
            self.btn_analyze.configure(state="normal")
            
            # Hide progress bar, show Play/Folder buttons
            self.progress_container.grid_remove()
            self.finish_row.grid()
            
            FloatingNotification(self.winfo_toplevel(), "Download completed successfully!", status="success")
            
            # Trigger refresh of history tab dynamically if exists
            try:
                self.winfo_toplevel().refresh_history_tab()
            except Exception:
                pass
                
        elif status == 'cancelled':
            self.is_downloading = False
            self.btn_action.configure(
                text=f"Download {self.tab_select.get()}", 
                fg_color=Theme.get_color("accent"), 
                hover_color=Theme.get_color("accent_hover"),
                state="normal"
            )
            self.url_entry.configure(state="normal")
            self.btn_analyze.configure(state="normal")
            self.progress_container.grid_remove()
            FloatingNotification(self.winfo_toplevel(), "Download cancelled.", status="error")
            
        elif status == 'error':
            self.is_downloading = False
            self.btn_action.configure(
                text=f"Download {self.tab_select.get()}", 
                fg_color=Theme.get_color("accent"), 
                hover_color=Theme.get_color("accent_hover"),
                state="normal"
            )
            self.url_entry.configure(state="normal")
            self.btn_analyze.configure(state="normal")
            self.progress_container.grid_remove()
            FloatingNotification(self.winfo_toplevel(), f"Error: {data.get('message')}", status="error")

    def play_downloaded_file(self):
        if not self.downloaded_file_path or not os.path.exists(self.downloaded_file_path):
            FloatingNotification(self.winfo_toplevel(), "File does not exist or was deleted.", status="error")
            return
        try:
            os.startfile(self.downloaded_file_path)
        except Exception as e:
            FloatingNotification(self.winfo_toplevel(), f"Could not play file: {str(e)}", status="error")

    def open_downloaded_folder(self):
        if not self.downloaded_file_path:
            FloatingNotification(self.winfo_toplevel(), "Invalid path.", status="error")
            return
            
        dir_path = os.path.dirname(self.downloaded_file_path)
        if not os.path.exists(dir_path):
            FloatingNotification(self.winfo_toplevel(), "Folder does not exist.", status="error")
            return
            
        try:
            if os.path.exists(self.downloaded_file_path):
                os.system(f'explorer /select,"{os.path.normpath(self.downloaded_file_path)}"')
            else:
                os.startfile(dir_path)
        except Exception as e:
            FloatingNotification(self.winfo_toplevel(), f"Could not open directory: {str(e)}", status="error")
