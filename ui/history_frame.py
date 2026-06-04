import os
import customtkinter as ctk
from core.database import Database
from ui.components import CardFrame, Fonts, Theme, AsyncImageLabel, FloatingNotification

class HistoryFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Header Controls (Search & Clear All)
        self.controls_row = ctk.CTkFrame(self, fg_color="transparent")
        self.controls_row.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        self.controls_row.grid_columnconfigure(0, weight=1)
        
        self.search_entry = ctk.CTkEntry(
            self.controls_row,
            placeholder_text="🔍 Search downloaded files...",
            font=Fonts.body(),
            fg_color=(Theme.get_color("card"), Theme.get_color("card"))
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.search_entry.bind("<KeyRelease>", self.filter_history)
        
        self.btn_clear = ctk.CTkButton(
            self.controls_row,
            text="🗑 Clear History",
            width=120,
            font=Fonts.body_bold(),
            fg_color="transparent",
            border_color=Theme.get_color("accent"),
            border_width=1,
            text_color=Theme.get_color("accent"),
            hover_color=("#FFF0F0", "#2D1010"),
            command=self.clear_all_history
        )
        self.btn_clear.grid(row=0, column=1)

        # Scrollable History List
        self.scroll_list = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_list.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        self.scroll_list.grid_columnconfigure(0, weight=1)
        
        self.all_history = []
        self.card_widgets = []
        
        self.refresh_history()

    def refresh_history(self):
        """Loads downloads from database and renders them."""
        # Clear existing card widgets
        for widget in self.card_widgets:
            widget.destroy()
        self.card_widgets.clear()
        
        try:
            self.all_history = Database.get_downloads()
        except Exception as e:
            self.all_history = []
            print(f"Error loading download history: {e}")
            
        if not self.all_history:
            self.show_empty_placeholder()
            return
            
        self.render_items(self.all_history)

    def show_empty_placeholder(self):
        lbl = ctk.CTkLabel(
            self.scroll_list,
            text="No download history yet.\nVideos you download will appear here.",
            font=Fonts.subheader(),
            text_color=Theme.get_color("text_secondary"),
            justify="center"
        )
        lbl.grid(row=0, column=0, sticky="nsew", pady=100)
        self.card_widgets.append(lbl)

    def render_items(self, items):
        for idx, item in enumerate(items):
            card = CardFrame(self.scroll_list)
            card.grid(row=idx, column=0, sticky="ew", padx=5, pady=5)
            card.grid_columnconfigure(2, weight=1) # Let the middle meta details expand
            
            # 1. Async Thumbnail Label
            thumb = AsyncImageLabel(card, width=110, height=62, corner_radius=6)
            thumb.grid(row=0, column=0, rowspan=2, padx=10, pady=10, sticky="w")
            thumb.set_image_from_url(item.get('thumbnail_url'))
            
            # 2. Main Title Row
            title_text = item.get('title', 'Unknown Video')
            # Shorten title if too long
            if len(title_text) > 65:
                title_text = title_text[:62] + "..."
                
            lbl_title = ctk.CTkLabel(
                card, 
                text=title_text, 
                font=Fonts.body_bold(), 
                anchor="w",
                justify="left"
            )
            lbl_title.grid(row=0, column=2, sticky="ew", padx=(5, 10), pady=(10, 0))
            
            # 3. Sub details Row (Channel, Duration, File Type, Quality, Size, Timestamp)
            details = (
                f"👤 {item.get('channel', 'Channel')}   "
                f"⏱️ {item.get('duration', '0:00')}   "
                f"💾 {item.get('file_size', '0MB')}   "
                f"🌟 {item.get('resolution', 'Unknown')}   "
                f"📅 {item.get('timestamp', '')}"
            )
            lbl_details = ctk.CTkLabel(
                card,
                text=details,
                font=Fonts.caption(),
                text_color=Theme.get_color("text_secondary"),
                anchor="w"
            )
            lbl_details.grid(row=1, column=2, sticky="ew", padx=(5, 10), pady=(0, 10))
            
            # 4. Action Buttons Column
            actions = ctk.CTkFrame(card, fg_color="transparent")
            actions.grid(row=0, column=3, rowspan=2, padx=10, pady=10, sticky="e")
            
            # Play / Open Folder / Delete Buttons
            btn_play = ctk.CTkButton(
                actions,
                text="▶ Play",
                width=65,
                height=26,
                font=Fonts.caption(),
                fg_color=Theme.get_color("success"),
                hover_color="#258537",
                command=lambda p=item.get('download_path'): self.play_file(p)
            )
            btn_play.grid(row=0, column=0, padx=2)
            
            btn_folder = ctk.CTkButton(
                actions,
                text="📂 Folder",
                width=65,
                height=26,
                font=Fonts.caption(),
                fg_color=Theme.get_color("info"),
                hover_color="#0756B3",
                command=lambda p=item.get('download_path'): self.open_folder(p)
            )
            btn_folder.grid(row=0, column=1, padx=2)
            
            btn_delete = ctk.CTkButton(
                actions,
                text="🗑️",
                width=30,
                height=26,
                font=Fonts.caption(),
                fg_color="transparent",
                border_color=Theme.get_color("accent"),
                border_width=1,
                text_color=Theme.get_color("accent"),
                hover_color=("#FFF0F0", "#2D1010"),
                command=lambda db_id=item.get('id'), p=item.get('download_path'): self.delete_record(db_id, p)
            )
            btn_delete.grid(row=0, column=2, padx=2)
            
            self.card_widgets.append(card)

    def filter_history(self, event=None):
        query = self.search_entry.get().lower().strip()
        if not query:
            self.render_items(self.all_history)
            return
            
        filtered = [
            item for item in self.all_history 
            if query in item.get('title', '').lower() or query in item.get('channel', '').lower()
        ]
        
        # Clear existing
        for widget in self.card_widgets:
            widget.destroy()
        self.card_widgets.clear()
        
        if not filtered:
            lbl = ctk.CTkLabel(
                self.scroll_list,
                text="No matching downloads found.",
                font=Fonts.subheader(),
                text_color=Theme.get_color("text_secondary")
            )
            lbl.grid(row=0, column=0, sticky="nsew", pady=50)
            self.card_widgets.append(lbl)
            return
            
        self.render_items(filtered)

    def play_file(self, file_path):
        if not file_path or not os.path.exists(file_path):
            FloatingNotification(self.winfo_toplevel(), "File does not exist or was deleted.", status="error")
            return
        try:
            os.startfile(file_path)
        except Exception as e:
            FloatingNotification(self.winfo_toplevel(), f"Could not play file: {str(e)}", status="error")

    def open_folder(self, file_path):
        if not file_path:
            FloatingNotification(self.winfo_toplevel(), "Path is invalid.", status="error")
            return
            
        dir_path = os.path.dirname(file_path)
        if not os.path.exists(dir_path):
            FloatingNotification(self.winfo_toplevel(), "Folder does not exist.", status="error")
            return
            
        try:
            # We want to open the explorer and select the file
            if os.path.exists(file_path):
                os.system(f'explorer /select,"{os.path.normpath(file_path)}"')
            else:
                os.startfile(dir_path)
        except Exception as e:
            FloatingNotification(self.winfo_toplevel(), f"Could not open directory: {str(e)}", status="error")

    def delete_record(self, db_id, file_path):
        # We can show a dialog box to ask if they want to delete the file as well
        dialog = ctk.CTkToplevel(self)
        dialog.title("Delete History")
        dialog.geometry("340x160")
        dialog.resizable(False, False)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        
        # Center dialog
        dialog.update_idletasks()
        w = dialog.winfo_width()
        h = dialog.winfo_height()
        extra_x = (dialog.winfo_screenwidth() - w) // 2
        extra_y = (dialog.winfo_screenheight() - h) // 2
        dialog.geometry(f"+{extra_x}+{extra_y}")

        lbl = ctk.CTkLabel(
            dialog, 
            text="Delete from download history?", 
            font=Fonts.subheader()
        )
        lbl.pack(pady=(15, 10))
        
        delete_file_var = ctk.BooleanVar(value=False)
        if file_path and os.path.exists(file_path):
            chk = ctk.CTkCheckBox(
                dialog, 
                text="Also delete file from disk", 
                font=Fonts.body(),
                variable=delete_file_var,
                hover_color=Theme.get_color("accent_hover"),
                fg_color=Theme.get_color("accent")
            )
            chk.pack(pady=5)
            
        btn_row = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_row.pack(pady=(15, 10))
        
        def do_delete():
            try:
                Database.delete_download(db_id)
                if delete_file_var.get() and file_path and os.path.exists(file_path):
                    os.remove(file_path)
                FloatingNotification(self.winfo_toplevel(), "Record deleted!", status="success")
            except Exception as e:
                FloatingNotification(self.winfo_toplevel(), f"Deletion failed: {e}", status="error")
            dialog.destroy()
            self.refresh_history()

        btn_yes = ctk.CTkButton(
            btn_row, 
            text="Delete", 
            width=90,
            font=Fonts.body_bold(),
            fg_color=Theme.get_color("accent"),
            hover_color=Theme.get_color("accent_hover"),
            command=do_delete
        )
        btn_yes.grid(row=0, column=0, padx=5)
        
        btn_no = ctk.CTkButton(
            btn_row, 
            text="Cancel", 
            width=90,
            font=Fonts.body_bold(),
            fg_color=Theme.get_color("border"),
            text_color=Theme.get_color("text_primary"),
            hover_color=Theme.get_color("card"),
            command=dialog.destroy
        )
        btn_no.grid(row=0, column=1, padx=5)

    def clear_all_history(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Clear History")
        dialog.geometry("320x130")
        dialog.resizable(False, False)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        
        # Center
        dialog.update_idletasks()
        extra_x = (dialog.winfo_screenwidth() - 320) // 2
        extra_y = (dialog.winfo_screenheight() - 130) // 2
        dialog.geometry(f"+{extra_x}+{extra_y}")

        lbl = ctk.CTkLabel(
            dialog, 
            text="Are you sure you want to clear all history?\nDownloaded files will not be deleted.", 
            font=Fonts.body_bold(),
            justify="center"
        )
        lbl.pack(pady=(15, 10))
        
        btn_row = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_row.pack(pady=10)
        
        def do_clear():
            try:
                Database.clear_history()
                FloatingNotification(self.winfo_toplevel(), "Download history cleared!", status="success")
            except Exception as e:
                FloatingNotification(self.winfo_toplevel(), f"Failed to clear history: {e}", status="error")
            dialog.destroy()
            self.refresh_history()

        btn_yes = ctk.CTkButton(
            btn_row, 
            text="Clear All", 
            width=90,
            font=Fonts.body_bold(),
            fg_color=Theme.get_color("accent"),
            hover_color=Theme.get_color("accent_hover"),
            command=do_clear
        )
        btn_yes.grid(row=0, column=0, padx=5)
        
        btn_no = ctk.CTkButton(
            btn_row, 
            text="Cancel", 
            width=90,
            font=Fonts.body_bold(),
            fg_color=Theme.get_color("border"),
            text_color=Theme.get_color("text_primary"),
            hover_color=Theme.get_color("card"),
            command=dialog.destroy
        )
        btn_no.grid(row=0, column=1, padx=5)
