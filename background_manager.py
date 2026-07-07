import os
import customtkinter as ctk
from PIL import Image

WELCOME_BG = "school_welcome_bg.png"
DEFAULT_DARK_BG = "default_dark_bg.png"
DEFAULT_LIGHT_BG = "default_light_bg.png"


class BackgroundManager:
    def __init__(self, root, app_data, get_ballot_frame, base_dir=None):
        self.root = root
        self.app_data = app_data
        self.get_ballot_frame = get_ballot_frame
        self.base_dir = base_dir or os.path.dirname(os.path.abspath(__file__))
        self.bg_label = None
        self.bg_image_data = None

    def _resolve_path(self, path):
        if not path: return path
        if os.path.isabs(path): return path
        return os.path.join(self.base_dir, path)

    def is_voting_screen(self):
        ballot = self.get_ballot_frame()
        try:
            return ballot is not None and ballot.winfo_exists()
        except Exception:
            return False

    def refresh(self, is_welcome_screen=None):
        if is_welcome_screen is None:
            is_welcome_screen = not self.is_voting_screen()

        if is_welcome_screen:
            target_path = self._resolve_path(WELCOME_BG)
        else:
            mode = ctk.get_appearance_mode().lower()
            filename = self.app_data.get("background_path_light" if mode == "light" else "background_path_dark",
                                         DEFAULT_LIGHT_BG if mode == "light" else DEFAULT_DARK_BG)
            target_path = self._resolve_path(filename)

        self._clear_background()

        if not target_path or not os.path.exists(target_path):
            print(f"[Background] Missing file: {target_path}")
            return

        try:
            # --- UPDATED TO MATCH SYSTEM WINDOW SIZE ---
            self.root.update_idletasks()
            win_w = self.root.winfo_screenwidth()
            win_h = self.root.winfo_screenheight()

            # Fallback to screen size if window hasn't rendered yet
            if win_w <= 1:
                win_w = self.root.winfo_screenwidth()
                win_h = self.root.winfo_screenheight()

            pil_image = Image.open(target_path)
            resized = pil_image.resize((win_w, win_h), Image.Resampling.LANCZOS)

            self.bg_image_data = ctk.CTkImage(
                light_image=resized,
                dark_image=resized,
                size=(win_w, win_h),
            )

            self.bg_label = ctk.CTkLabel(self.root, text="", image=self.bg_image_data)
            self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
            self.bg_label.lower()

            for widget in self.root.winfo_children():
                if widget != self.bg_label:
                    widget.lift()
        except Exception as e:
            print(f"[Background] Error loading {target_path}: {e}")

    def refresh_welcome(self):
        self.refresh(is_welcome_screen=True)

    def refresh_voting(self):
        self.refresh(is_welcome_screen=False)

    def refresh_auto(self):
        self.refresh(is_welcome_screen=None)

    def _clear_background(self):
        if self.bg_label is not None:
            self.bg_label.destroy()
            self.bg_label = None