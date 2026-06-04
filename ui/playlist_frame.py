import os
import threading
import customtkinter as ctk
from core.config import Config
from core.downloader import YouTubeDownloader
from ui.components import CardFrame, Fonts, Theme, AsyncImageLabel, FloatingNotification

class PlaylistFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Core state
        self.downloader = YouTubeDownloader()
        self.playlist_data = None
        self.checkbox_vars = {}
        self.is_downloading = False
        self.cancel_queue_flag = False
        
        # 1. URL Entry Area
        self.create_url_section()
        
        # 2. Main content area (split into metadata / items grid)
        self.main_content = ctk.CTkFrame(self, fg_color="transparent")
        self.main_content.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        self.main_content.grid_columnconfigure(0, weight=3) # playlist items
        self.main_content.grid_columnconfigure(1, weight=2) # control sidebar
        self.main_content.grid_rowconfigure(0, weight=1)

        # 2a. Left Area: Playlist Item List
        self.left_col = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        self.left_col.grid_columnconfigure(0, weight=1)
        self.left_col.grid_rowconfigure(1, weight=1)
        
        # Selection options bar (Select All / None)
        self.select_bar = ctk.CTkFrame(self.left_col, fg_color="transparent", height=35)
        self.select_bar.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        self.select_bar.grid_remove() # Hide initially
        
        self.btn_select_all = ctk.CTkButton(
            self.select_bar, text="☑ Select All", width=100, height=26,
            font=Fonts.caption(), fg_color=Theme.get_color("border"), text_color=Theme.get_color("text_primary"),
            hover_color=Theme.get_color("card"), command=self.select_all
        )
        self.btn_select_all.pack(side="left", padx=5)
        
        self.btn_select_none = ctk.CTkButton(
            self.select_bar, text="☐ Select None", width=100, height=26,
            font=Fonts.caption(), fg_color=Theme.get_color("border"), text_color=Theme.get_color("text_primary"),
            hover_color=Theme.get_color("card"), command=self.select_none
        )
        self.btn_select_none.pack(side="left", padx=5)
        
        # Scrollable items frame
        self.items_scroll = ctk.CTkScrollableFrame(self.left_col, fg_color="transparent")
        self.items_scroll.grid(row=1, column=0, sticky="nsew")
        self.items_scroll.grid_columnconfigure(0, weight=1)
        
        self.item_cards = []
        self.show_empty_placeholder()

        # 2b. Right Area: Playlist Meta & Config Panel
        self.right_col = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.right_col.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        self.right_col.grid_columnconfigure(0, weight=1)
        
        # We will pack inside right_col dynamically when analyzed

    def show_empty_placeholder(self):
        self.placeholder_lbl = ctk.CTkLabel(
            self.items_scroll,
            text="Enter a playlist URL and click 'Analyze' to load videos.",
            font=Fonts.subheader(),
            text_color=Theme.get_color("text_secondary")
        )
        self.placeholder_lbl.grid(row=0, column=0, pady=100)

    def create_url_section(self):
        card = CardFrame(self)
        card.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        card.grid_columnconfigure(0, weight=1)
        
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.grid(row=0, column=0, sticky="ew", padx=15, pady=15)
        row.grid_columnconfigure(0, weight=1)
        
        self.url_entry = ctk.CTkEntry(
            row,
            placeholder_text="Enter YouTube Playlist URL...",
            font=Fonts.body()
        )
        self.url_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        # Bind Paste command to automatically paste from clipboard if clicked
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
            FloatingNotification(self.winfo_toplevel(), "Please enter a valid playlist URL.", status="error")
            return
            
        self.btn_analyze.configure(state="disabled", text="Analyzing...")
        self.placeholder_lbl.configure(text="Fetching playlist metadata, please wait...")
        
        # Clear existing
        for c in self.item_cards:
            c.destroy()
        self.item_cards.clear()
        self.checkbox_vars.clear()
        
        # Clear Right Column
        for w in self.right_col.winfo_children():
            w.destroy()

        def worker():
            try:
                data = self.downloader.fetch_metadata(url)
                if data.get('type') != 'playlist':
                    raise Exception("Provided URL is not a playlist link. Try the Single Download tab.")
                self.after(0, lambda: self.on_analyze_success(data))
            except Exception as e:
                self.after(0, lambda: self.on_analyze_failed(str(e)))
                
        threading.Thread(target=worker, daemon=True).start()

    def on_analyze_success(self, data):
        self.btn_analyze.configure(state="normal", text="Analyze")
        self.playlist_data = data
        self.placeholder_lbl.grid_remove()
        self.select_bar.grid()
        
        # Render playlist entries
        for idx, entry in enumerate(data['entries']):
            card = CardFrame(self.items_scroll)
            card.grid(row=idx, column=0, sticky="ew", padx=5, pady=3)
            card.grid_columnconfigure(2, weight=1)
            
            var = ctk.BooleanVar(value=True)
            self.checkbox_vars[entry['id']] = var
            
            chk = ctk.CTkCheckBox(
                card, text="", variable=var, width=20, height=20,
                fg_color=Theme.get_color("accent"), hover_color=Theme.get_color("accent_hover")
            )
            chk.grid(row=0, column=0, padx=(10, 5), pady=10, sticky="w")
            
            img = AsyncImageLabel(card, width=70, height=40, corner_radius=4)
            img.grid(row=0, column=1, padx=5, pady=5, sticky="w")
            img.set_image_from_url(entry['thumbnail'])
            
            lbl_title = ctk.CTkLabel(
                card, 
                text=entry['title'][:55] + ("..." if len(entry['title']) > 55 else ""),
                font=Fonts.body(),
                anchor="w",
                justify="left"
            )
            lbl_title.grid(row=0, column=2, sticky="ew", padx=5)
            
            lbl_duration = ctk.CTkLabel(
                card, 
                text=entry['duration_str'], 
                font=Fonts.caption(), 
                text_color=Theme.get_color("text_secondary")
            )
            lbl_duration.grid(row=0, column=3, padx=10)
            
            self.item_cards.append(card)
            
        self.render_controls_sidebar()
        FloatingNotification(self.winfo_toplevel(), "Playlist analyzed successfully!", status="success")

    def on_analyze_failed(self, error):
        self.btn_analyze.configure(state="normal", text="Analyze")
        self.placeholder_lbl.configure(text=f"Error: {error}")
        self.placeholder_lbl.grid()
        self.select_bar.grid_remove()
        FloatingNotification(self.winfo_toplevel(), error, status="error")

    def select_all(self):
        for var in self.checkbox_vars.values():
            var.set(True)

    def select_none(self):
        for var in self.checkbox_vars.values():
            var.set(False)

    def render_controls_sidebar(self):
        # 1. Config Card
        card_config = CardFrame(self.right_col)
        card_config.pack(fill="x", pady=(0, 10))
        card_config.grid_columnconfigure(0, weight=1)
        
        lbl_title = ctk.CTkLabel(card_config, text="Playlist Downloader", font=Fonts.header(), anchor="w")
        lbl_title.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 2))
        
        lbl_info = ctk.CTkLabel(
            card_config, 
            text=f"🎵 {self.playlist_data['title']}\n👤 By {self.playlist_data['uploader']}\n📦 Total {self.playlist_data['video_count']} videos", 
            font=Fonts.body(), 
            text_color=Theme.get_color("text_secondary"),
            anchor="w",
            justify="left"
        )
        lbl_info.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 15))
        
        # Select Format Type Toggle
        fmt_lbl = ctk.CTkLabel(card_config, text="Format Type", font=Fonts.body_bold(), anchor="w")
        fmt_lbl.grid(row=2, column=0, sticky="w", padx=15, pady=(0, 2))
        
        self.type_tab = ctk.CTkSegmentedButton(
            card_config,
            values=["Video", "Audio"],
            font=Fonts.body_bold(),
            selected_color=Theme.get_color("accent"),
            selected_hover_color=Theme.get_color("accent_hover"),
            command=self.toggle_type
        )
        self.type_tab.grid(row=3, column=0, sticky="ew", padx=15, pady=(0, 15))
        self.type_tab.set("Video")
        
        # Resolution Dropdown
        self.res_lbl = ctk.CTkLabel(card_config, text="Max Resolution", font=Fonts.body_bold(), anchor="w")
        self.res_lbl.grid(row=4, column=0, sticky="w", padx=15, pady=(0, 2))
        
        self.res_opt = ctk.CTkOptionMenu(
            card_config,
            values=["Best Quality", "Full HD (1080p)", "HD (720p)", "480p", "360p"],
            font=Fonts.body(),
            dropdown_font=Fonts.body(),
            fg_color=Theme.get_color("accent"),
            button_color=Theme.get_color("accent"),
            button_hover_color=Theme.get_color("accent_hover")
        )
        self.res_opt.grid(row=5, column=0, sticky="ew", padx=15, pady=(0, 15))
        self.res_opt.set("HD (720p)") # Default to 720p for fast playlists, ffmpeg handles higher resolution merging
        
        # Audio Quality options
        self.audio_lbl = ctk.CTkLabel(card_config, text="Audio Bitrate", font=Fonts.body_bold(), anchor="w")
        self.audio_lbl.grid(row=6, column=0, sticky="w", padx=15, pady=(0, 2))
        self.audio_lbl.grid_remove() # Hidden initially
        
        self.audio_opt = ctk.CTkOptionMenu(
            card_config,
            values=["MP3 (320kbps)", "MP3 (256kbps)", "MP3 (128kbps)", "M4A (High)", "WAV (Lossless)"],
            font=Fonts.body(),
            dropdown_font=Fonts.body(),
            fg_color=Theme.get_color("accent"),
            button_color=Theme.get_color("accent"),
            button_hover_color=Theme.get_color("accent_hover")
        )
        self.audio_opt.grid(row=7, column=0, sticky="ew", padx=15, pady=(0, 15))
        self.audio_opt.grid_remove()
        
        # Download button
        self.btn_download = ctk.CTkButton(
            card_config,
            text="Download Selected",
            font=Fonts.body_bold(),
            height=36,
            fg_color=Theme.get_color("accent"),
            hover_color=Theme.get_color("accent_hover"),
            command=self.start_download
        )
        self.btn_download.grid(row=8, column=0, sticky="ew", padx=15, pady=(0, 15))
        
        # 2. Realtime Progress Card
        self.card_progress = CardFrame(self.right_col)
        self.card_progress.pack(fill="x", pady=5)
        self.card_progress.grid_columnconfigure(0, weight=1)
        
        self.lbl_prog_title = ctk.CTkLabel(self.card_progress, text="Progress Status", font=Fonts.subheader(), anchor="w")
        self.lbl_prog_title.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 2))
        
        self.lbl_prog_desc = ctk.CTkLabel(
            self.card_progress, 
            text="Queue is idle.", 
            font=Fonts.caption(), 
            text_color=Theme.get_color("text_secondary"),
            anchor="w"
        )
        self.lbl_prog_desc.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))
        
        self.progress_bar = ctk.CTkProgressBar(self.card_progress, height=8, fg_color=Theme.get_color("border"), progress_color=Theme.get_color("accent"))
        self.progress_bar.grid(row=2, column=0, sticky="ew", padx=15, pady=(0, 10))
        self.progress_bar.set(0)
        
        self.lbl_speed_eta = ctk.CTkLabel(
            self.card_progress, 
            text="Speed: 0 KB/s | ETA: --s", 
            font=Fonts.caption(),
            anchor="w"
        )
        self.lbl_speed_eta.grid(row=3, column=0, sticky="ew", padx=15, pady=(0, 15))

    def toggle_type(self, value):
        if value == "Video":
            self.audio_lbl.grid_remove()
            self.audio_opt.grid_remove()
            self.res_lbl.grid()
            self.res_opt.grid()
        else:
            self.res_lbl.grid_remove()
            self.res_opt.grid_remove()
            self.audio_lbl.grid()
            self.audio_opt.grid()

    def start_download(self):
        if self.is_downloading:
            # Cancel clicked
            self.cancel_queue_flag = True
            self.downloader.cancel()
            self.btn_download.configure(text="Cancelling...")
            return

        # Get checked items
        selected_entries = []
        for entry in self.playlist_data['entries']:
            if self.checkbox_vars.get(entry['id']) and self.checkbox_vars[entry['id']].get():
                selected_entries.append(entry)
                
        if not selected_entries:
            FloatingNotification(self.winfo_toplevel(), "No videos selected to download.", status="error")
            return
            
        self.is_downloading = True
        self.cancel_queue_flag = False
        self.btn_download.configure(text="🛑 Cancel Queue", fg_color="#C0392B", hover_color="#922B21")
        self.url_entry.configure(state="disabled")
        self.btn_analyze.configure(state="disabled")
        
        # Compile formats
        option = {
            'type': self.type_tab.get().lower(),
            'download_dir': Config.get("download_dir")
        }
        
        if option['type'] == 'video':
            res_val = self.res_opt.get()
            res_map = {
                "Best Quality": "best",
                "Full HD (1080p)": "1080",
                "HD (720p)": "720",
                "480p": "480",
                "360p": "360"
            }
            option['resolution'] = res_map.get(res_val, "best")
        else:
            audio_val = self.audio_opt.get()
            if "MP3" in audio_val:
                option['audio_format'] = "mp3"
                option['audio_quality'] = "320" if "320" in audio_val else ("256" if "256" in audio_val else "128")
            elif "M4A" in audio_val:
                option['audio_format'] = "m4a"
                option['audio_quality'] = "192"
            else: # WAV
                option['audio_format'] = "wav"
                option['audio_quality'] = "320"

        # Start downloading loop in separate thread
        def loop_worker():
            total = len(selected_entries)
            for index, entry in enumerate(selected_entries):
                if self.cancel_queue_flag:
                    break
                    
                # Update status
                self.after(0, lambda e=entry, idx=index: self.update_active_item_ui(e, idx + 1, total))
                
                # Download wrapper with progress updates
                def progress_cb(prog_data):
                    self.after(0, lambda: self.update_download_progress_ui(prog_data))

                success = self.downloader.download_video(entry['url'], option, callback=progress_cb)
                if not success and self.cancel_queue_flag:
                    break
                    
            self.after(0, self.on_queue_finished)

        threading.Thread(target=loop_worker, daemon=True).start()

    def update_active_item_ui(self, entry, active_num, total_num):
        self.lbl_prog_title.configure(text=f"Progress ({active_num}/{total_num})")
        title_disp = entry['title'][:40] + ("..." if len(entry['title']) > 40 else "")
        self.lbl_prog_desc.configure(text=f"Active: {title_disp}")
        self.progress_bar.set(0)
        self.lbl_speed_eta.configure(text="Connecting to stream...")

    def update_download_progress_ui(self, data):
        status = data.get('status')
        if status == 'downloading':
            percent = data.get('percent', 0)
            self.progress_bar.set(percent / 100.0)
            self.lbl_speed_eta.configure(
                text=f"Speed: {data.get('speed')} | ETA: {data.get('eta')} ({data.get('downloaded')} / {data.get('total')})"
            )
        elif status == 'merging':
            self.progress_bar.set(1.0)
            self.lbl_speed_eta.configure(text="Merging video/audio streams...")

    def on_queue_finished(self):
        self.is_downloading = False
        self.btn_download.configure(
            text="Download Selected", 
            fg_color=Theme.get_color("accent"), 
            hover_color=Theme.get_color("accent_hover")
        )
        self.url_entry.configure(state="normal")
        self.btn_analyze.configure(state="normal")
        self.progress_bar.set(1.0)
        
        if self.cancel_queue_flag:
            self.lbl_prog_desc.configure(text="Queue was cancelled.")
            self.lbl_speed_eta.configure(text="Cancelled.")
            FloatingNotification(self.winfo_toplevel(), "Playlist download cancelled.", status="error")
        else:
            self.lbl_prog_desc.configure(text="All downloads completed successfully!")
            self.lbl_speed_eta.configure(text="Finished.")
            FloatingNotification(self.winfo_toplevel(), "All items downloaded successfully!", status="success")
            
        # Refresh history panel if active
        try:
            self.winfo_toplevel().refresh_history_tab()
        except Exception:
            pass
