import io
import urllib.request
import threading
import customtkinter as ctk
from PIL import Image, ImageTk

# Color Palette Definitions
BG_COLOR_DARK = "#121212"
CARD_COLOR_DARK = "#1E1E1E"
CARD_BORDER_DARK = "#2A2A2A"
TEXT_PRIMARY_DARK = "#FFFFFF"
TEXT_SECONDARY_DARK = "#A0A0A0"
ACCENT_RED = "#FF0000"
ACCENT_RED_HOVER = "#CC0000"
GREEN_SUCCESS = "#2EA043"
BLUE_INFO = "#0969DA"

# Light theme fallbacks
BG_COLOR_LIGHT = "#F5F5F7"
CARD_COLOR_LIGHT = "#FFFFFF"
CARD_BORDER_LIGHT = "#E0E0E0"
TEXT_PRIMARY_LIGHT = "#1C1C1E"
TEXT_SECONDARY_LIGHT = "#8E8E93"

class Theme:
    @staticmethod
    def get_color(color_name):
        mode = ctk.get_appearance_mode()
        if mode == "Dark":
            return {
                "bg": BG_COLOR_DARK,
                "card": CARD_COLOR_DARK,
                "border": CARD_BORDER_DARK,
                "text_primary": TEXT_PRIMARY_DARK,
                "text_secondary": TEXT_SECONDARY_DARK,
                "accent": ACCENT_RED,
                "accent_hover": ACCENT_RED_HOVER,
                "success": GREEN_SUCCESS,
                "info": BLUE_INFO
            }.get(color_name)
        else:
            return {
                "bg": BG_COLOR_LIGHT,
                "card": CARD_COLOR_LIGHT,
                "border": CARD_BORDER_LIGHT,
                "text_primary": TEXT_PRIMARY_LIGHT,
                "text_secondary": TEXT_SECONDARY_LIGHT,
                "accent": ACCENT_RED,
                "accent_hover": ACCENT_RED_HOVER,
                "success": GREEN_SUCCESS,
                "info": BLUE_INFO
            }.get(color_name)

class Fonts:
    @staticmethod
    def title():
        return ctk.CTkFont(family="Inter", size=24, weight="bold")
    
    @staticmethod
    def header():
        return ctk.CTkFont(family="Inter", size=18, weight="bold")
    
    @staticmethod
    def subheader():
        return ctk.CTkFont(family="Inter", size=14, weight="bold")
        
    @staticmethod
    def body_bold():
        return ctk.CTkFont(family="Inter", size=13, weight="bold")
        
    @staticmethod
    def body():
        return ctk.CTkFont(family="Inter", size=13, weight="normal")
        
    @staticmethod
    def caption():
        return ctk.CTkFont(family="Inter", size=11, weight="normal")

class CardFrame(ctk.CTkFrame):
    """A premium custom card frame with standard dark/light styling."""
    def __init__(self, master, **kwargs):
        super().__init__(
            master, 
            fg_color=(CARD_COLOR_LIGHT, CARD_COLOR_DARK),
            border_color=(CARD_BORDER_LIGHT, CARD_BORDER_DARK),
            border_width=1,
            corner_radius=12,
            **kwargs
        )

class AsyncImageLabel(ctk.CTkLabel):
    """An image label that fetches its content from a URL asynchronously without freezing the UI."""
    def __init__(self, master, width=120, height=90, default_image_path=None, **kwargs):
        self.target_width = width
        self.target_height = height
        
        # Create a placeholder image
        placeholder = Image.new("RGB", (width, height), color=CARD_COLOR_DARK)
        self.placeholder_ctk = ctk.CTkImage(light_image=placeholder, dark_image=placeholder, size=(width, height))
        
        super().__init__(master, image=self.placeholder_ctk, text="", **kwargs)
        self.current_url = None

    def set_image_from_url(self, url):
        if not url:
            self.configure(image=self.placeholder_ctk)
            return
            
        if url == self.current_url:
            return
            
        self.current_url = url
        
        def loader():
            try:
                # Add headers to avoid HTTP 403 Forbidden
                req = urllib.request.Request(
                    url, 
                    headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
                )
                with urllib.request.urlopen(req, timeout=5) as response:
                    img_data = response.read()
                    
                img = Image.open(io.BytesIO(img_data))
                # Resize and create CTkImage
                ctk_img = ctk.CTkImage(
                    light_image=img,
                    dark_image=img,
                    size=(self.target_width, self.target_height)
                )
                
                # Check if url hasn't changed in the meantime
                if url == self.current_url:
                    self.after(0, lambda: self.configure(image=ctk_img))
            except Exception as e:
                # Fallback to placeholder if download fails
                print(f"Failed to load image from {url}: {e}")
                self.after(0, lambda: self.configure(image=self.placeholder_ctk))

        threading.Thread(target=loader, daemon=True).start()

    def clear(self):
        self.current_url = None
        self.configure(image=self.placeholder_ctk)

class FloatingNotification(ctk.CTkFrame):
    """A transient toast notification that slides/fades into view."""
    def __init__(self, master, message, status="success", duration=3000, **kwargs):
        color = Theme.get_color("success") if status == "success" else Theme.get_color("accent")
        super().__init__(
            master,
            fg_color=color,
            corner_radius=8,
            height=40,
            **kwargs
        )
        self.duration = duration
        
        label = ctk.CTkLabel(
            self,
            text=message,
            font=Fonts.body_bold(),
            text_color="#FFFFFF"
        )
        label.pack(padx=16, pady=8, fill="both", expand=True)
        
        # Position at the top right of the master window
        self.place(relx=0.95, rely=0.05, anchor="ne")
        
        # Self destruct
        self.after(self.duration, self.destroy)
