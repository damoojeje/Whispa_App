"""
Logo component for Whispa App.

Provides scalable logo display with theme support.
"""

import tkinter as tk
from typing import Optional
import logging

try:
    import customtkinter as ctk
except ImportError:
    ctk = None

from ..themes import get_theme_manager


class WhispaLogo:
    """Whispa App logo component with theme support."""

    def __init__(self, parent, size: str = "medium", show_text: bool = True):
        """Initialize logo component."""
        self.parent = parent
        self.size = size
        self.show_text = show_text
        self.theme_manager = get_theme_manager()

        # Logo configurations
        self.sizes = {
            "small": {"icon_size": 16, "font_size": 10},
            "medium": {"icon_size": 24, "font_size": 14},
            "large": {"icon_size": 32, "font_size": 18},
            "xlarge": {"icon_size": 48, "font_size": 24}
        }

        # Logo elements
        self.logo_icons = {
            "primary": "🎙️",     # Microphone (primary choice)
            "wave": "〰️",        # Wave pattern
            "sound": "🔊",       # Sound symbol
            "speech": "💬",      # Speech bubble
            "text": "W"          # Text fallback
        }

        self.frame = None
        self.logo_label = None
        self.text_label = None

        self._create_logo()
        self._apply_theme()

        # Register for theme changes
        self.theme_manager.add_theme_change_callback(self._on_theme_changed)

    def _create_logo(self):
        """Create logo component."""
        # Main container
        if ctk:
            self.frame = ctk.CTkFrame(self.parent, fg_color="transparent")
        else:
            self.frame = tk.Frame(self.parent)

        config = self.sizes.get(self.size, self.sizes["medium"])

        # Try to use emoji icon first
        try:
            icon = self.logo_icons["primary"]
            test_label = tk.Label(self.parent)
            test_label.config(text=icon, font=("Segoe UI Emoji", config["icon_size"]))
            test_label.destroy()  # Test if emoji works

            if ctk:
                self.logo_label = ctk.CTkLabel(
                    self.frame,
                    text=icon,
                    font=("Segoe UI Emoji", config["icon_size"])
                )
            else:
                self.logo_label = tk.Label(
                    self.frame,
                    text=icon,
                    font=("Segoe UI Emoji", config["icon_size"])
                )

        except Exception:
            # Fallback to text
            if ctk:
                self.logo_label = ctk.CTkLabel(
                    self.frame,
                    text="W",
                    font=("Segoe UI", config["icon_size"], "bold")
                )
            else:
                self.logo_label = tk.Label(
                    self.frame,
                    text="W",
                    font=("Segoe UI", config["icon_size"], "bold")
                )

        # Position logo
        if self.show_text:
            self.logo_label.pack(side="left", padx=(0, 8))
        else:
            self.logo_label.pack()

        # App name text
        if self.show_text:
            if ctk:
                self.text_label = ctk.CTkLabel(
                    self.frame,
                    text="Whispa App",
                    font=("Segoe UI", config["font_size"], "bold")
                )
            else:
                self.text_label = tk.Label(
                    self.frame,
                    text="Whispa App",
                    font=("Segoe UI", config["font_size"], "bold")
                )

            self.text_label.pack(side="left")

    def _apply_theme(self):
        """Apply current theme to logo."""
        try:
            colors = self.theme_manager.get_theme_colors()

            if not ctk:
                # Apply colors to tkinter widgets
                bg_color = colors.get("bg_primary", "#ffffff")
                text_color = colors.get("text_primary", "#000000")
                accent_color = colors.get("accent_primary", "#2196F3")

                if self.frame:
                    self.frame.config(bg=bg_color)

                if self.logo_label:
                    self.logo_label.config(bg=bg_color, fg=accent_color)

                if self.text_label:
                    self.text_label.config(bg=bg_color, fg=text_color)

        except Exception as e:
            logging.error(f"Failed to apply theme to logo: {e}")

    def _on_theme_changed(self, old_theme: str, new_theme: str, colors: dict):
        """Handle theme change."""
        self._apply_theme()

    def set_size(self, size: str):
        """Change logo size."""
        if size in self.sizes:
            self.size = size
            # Recreate logo with new size
            if self.frame:
                self.frame.destroy()
            self._create_logo()
            self._apply_theme()

    def set_icon(self, icon_key: str):
        """Change logo icon."""
        if icon_key in self.logo_icons and self.logo_label:
            icon = self.logo_icons[icon_key]
            try:
                self.logo_label.configure(text=icon)
            except Exception as e:
                logging.error(f"Failed to set logo icon: {e}")

    def pack(self, **kwargs):
        """Pack the logo frame."""
        if self.frame:
            self.frame.pack(**kwargs)

    def grid(self, **kwargs):
        """Grid the logo frame."""
        if self.frame:
            self.frame.grid(**kwargs)

    def place(self, **kwargs):
        """Place the logo frame."""
        if self.frame:
            self.frame.place(**kwargs)

    def destroy(self):
        """Clean up logo component."""
        if self.theme_manager:
            self.theme_manager.remove_theme_change_callback(self._on_theme_changed)

        if self.frame:
            self.frame.destroy()


class AnimatedLogo(WhispaLogo):
    """Animated version of the Whispa logo."""

    def __init__(self, parent, size: str = "medium", show_text: bool = True):
        """Initialize animated logo."""
        super().__init__(parent, size, show_text)
        self.animation_active = False
        self.animation_step = 0

        # Animation frames
        self.animation_frames = ["🎙️", "🔊", "📻", "🎵", "🎶"]
        self.animation_speed = 500  # milliseconds

    def start_animation(self):
        """Start logo animation."""
        self.animation_active = True
        self._animate()

    def stop_animation(self):
        """Stop logo animation."""
        self.animation_active = False
        # Reset to primary icon
        if self.logo_label:
            try:
                self.logo_label.configure(text=self.logo_icons["primary"])
            except Exception:
                pass

    def _animate(self):
        """Animate logo icon."""
        if not self.animation_active or not self.logo_label:
            return

        try:
            # Get current frame
            current_frame = self.animation_frames[self.animation_step]
            self.logo_label.configure(text=current_frame)

            # Move to next frame
            self.animation_step = (self.animation_step + 1) % len(self.animation_frames)

            # Schedule next frame
            if self.parent and self.animation_active:
                self.parent.after(self.animation_speed, self._animate)

        except Exception as e:
            logging.error(f"Logo animation error: {e}")
            self.stop_animation()


def create_logo(parent, size: str = "medium", show_text: bool = True, animated: bool = False) -> WhispaLogo:
    """Factory function to create logo component."""
    if animated:
        return AnimatedLogo(parent, size, show_text)
    else:
        return WhispaLogo(parent, size, show_text)


def create_header_logo(parent) -> WhispaLogo:
    """Create logo suitable for app header."""
    return create_logo(parent, size="large", show_text=True, animated=False)


def create_favicon_logo(parent) -> WhispaLogo:
    """Create small logo suitable for favicon/icon use."""
    return create_logo(parent, size="small", show_text=False, animated=False)