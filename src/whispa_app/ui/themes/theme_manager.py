"""
Theme management system for Whispa App.

Provides light/dark theme support with persistent settings and smooth transitions.
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from pathlib import Path


class ThemeManager:
    """Manages application themes with persistent storage and smooth transitions."""

    # Theme color definitions
    THEMES = {
        "light": {
            "name": "Light",
            "bg_primary": "#ffffff",
            "bg_secondary": "#f0f0f0",
            "bg_tertiary": "#e0e0e0",
            "text_primary": "#000000",
            "text_secondary": "#333333",
            "accent_primary": "#0078d4",  # Microsoft Blue
            "accent_secondary": "#005a9e",
            "border_color": "#cccccc",
            "success_color": "#28a745",
            "warning_color": "#ffc107",
            "error_color": "#dc3545",
            "button_bg": "#0078d4",
            "button_fg": "#ffffff",
            "button_hover": "#106ebe",
            "panel_bg": "#fafafa",
            "panel_border": "#e1e1e1"
        },
        "dark": {
            "name": "Dark",
            "bg_primary": "#1e1e1e",
            "bg_secondary": "#2d2d2d",
            "bg_tertiary": "#3c3c3c",
            "text_primary": "#ffffff",
            "text_secondary": "#cccccc",
            "accent_primary": "#0078d4",
            "accent_secondary": "#106ebe",
            "border_color": "#555555",
            "success_color": "#107c10",
            "warning_color": "#ffb900",
            "error_color": "#d13438",
            "button_bg": "#0078d4",
            "button_fg": "#ffffff",
            "button_hover": "#106ebe",
            "panel_bg": "#252525",
            "panel_border": "#404040"
        },
        "auto": {
            "name": "Auto (System)",
            "follows_system": True
        }
    }

    def __init__(self, config_dir: Optional[Path] = None):
        """Initialize theme manager with optional config directory."""
        self.config_dir = config_dir or self._get_default_config_dir()
        self.config_file = self.config_dir / "theme_config.json"
        self.current_theme = "auto"
        self.theme_change_callbacks = []

        # Ensure config directory exists
        self.config_dir.mkdir(parents=True, exist_ok=True)

        # Load saved theme preference
        self._load_theme_preference()

        logging.info(f"ThemeManager initialized with theme: {self.current_theme}")

    def _get_default_config_dir(self) -> Path:
        """Get default configuration directory based on OS."""
        if os.name == 'nt':  # Windows
            config_base = Path(os.environ.get('APPDATA', ''))
        else:  # macOS/Linux
            config_base = Path.home() / '.config'

        return config_base / 'whispa_app'

    def _load_theme_preference(self):
        """Load saved theme preference from config file."""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.current_theme = config.get('theme', 'auto')
                    logging.info(f"Loaded theme preference: {self.current_theme}")
        except Exception as e:
            logging.warning(f"Failed to load theme preference: {e}")
            self.current_theme = "auto"

    def _save_theme_preference(self):
        """Save current theme preference to config file."""
        try:
            config = {
                'theme': self.current_theme,
                'last_updated': str(Path(__file__).stat().st_mtime)
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            logging.info(f"Saved theme preference: {self.current_theme}")
        except Exception as e:
            logging.error(f"Failed to save theme preference: {e}")

    def get_available_themes(self) -> Dict[str, str]:
        """Get list of available themes with display names."""
        return {key: theme.get('name', key.title())
                for key, theme in self.THEMES.items()}

    def get_current_theme(self) -> str:
        """Get current theme identifier."""
        return self.current_theme

    def get_theme_colors(self, theme_name: Optional[str] = None) -> Dict[str, str]:
        """Get color scheme for specified theme or current theme."""
        theme_name = theme_name or self.current_theme

        # Handle auto theme by detecting system preference
        if theme_name == "auto":
            theme_name = self._detect_system_theme()

        if theme_name not in self.THEMES:
            logging.warning(f"Unknown theme '{theme_name}', falling back to light")
            theme_name = "light"

        return self.THEMES[theme_name].copy()

    def _detect_system_theme(self) -> str:
        """Detect system theme preference."""
        try:
            if os.name == 'nt':  # Windows
                import winreg
                try:
                    registry = winreg.ConnectRegistry(None, winreg.HKEY_CURRENT_USER)
                    key = winreg.OpenKey(registry,
                        r"SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize")
                    apps_use_light_theme, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                    winreg.CloseKey(key)
                    return "light" if apps_use_light_theme else "dark"
                except (FileNotFoundError, OSError):
                    pass
            else:  # macOS/Linux - simplified detection
                # This could be enhanced with proper system detection
                return "light"
        except Exception as e:
            logging.warning(f"System theme detection failed: {e}")

        # Default fallback
        return "light"

    def set_theme(self, theme_name: str, save: bool = True) -> bool:
        """Set current theme and optionally save preference."""
        if theme_name not in self.THEMES:
            logging.error(f"Invalid theme name: {theme_name}")
            return False

        old_theme = self.current_theme
        self.current_theme = theme_name

        if save:
            self._save_theme_preference()

        # Notify callbacks about theme change
        self._notify_theme_change(old_theme, theme_name)

        logging.info(f"Theme changed from '{old_theme}' to '{theme_name}'")
        return True

    def toggle_theme(self) -> str:
        """Toggle between light and dark themes (skips auto)."""
        current = self.get_current_theme()
        if current == "auto":
            # Auto theme - switch to opposite of detected system theme
            detected = self._detect_system_theme()
            new_theme = "dark" if detected == "light" else "light"
        elif current == "light":
            new_theme = "dark"
        else:  # dark or unknown
            new_theme = "light"

        self.set_theme(new_theme)
        return new_theme

    def add_theme_change_callback(self, callback):
        """Add callback to be notified when theme changes."""
        if callback not in self.theme_change_callbacks:
            self.theme_change_callbacks.append(callback)

    def remove_theme_change_callback(self, callback):
        """Remove theme change callback."""
        if callback in self.theme_change_callbacks:
            self.theme_change_callbacks.remove(callback)

    def _notify_theme_change(self, old_theme: str, new_theme: str):
        """Notify all callbacks about theme change."""
        for callback in self.theme_change_callbacks:
            try:
                callback(old_theme, new_theme, self.get_theme_colors(new_theme))
            except Exception as e:
                logging.error(f"Theme change callback failed: {e}")

    def get_customtkinter_appearance(self) -> str:
        """Get CustomTkinter appearance mode for current theme."""
        theme_colors = self.get_theme_colors()
        if "follows_system" in theme_colors:
            return "system"
        elif theme_colors.get("bg_primary") == "#1e1e1e":
            return "dark"
        else:
            return "light"

    def apply_to_customtkinter(self):
        """Apply current theme to CustomTkinter appearance mode."""
        try:
            import customtkinter as ctk
            appearance = self.get_customtkinter_appearance()
            ctk.set_appearance_mode(appearance)
            logging.info(f"Applied theme to CustomTkinter: {appearance}")
        except ImportError:
            logging.warning("CustomTkinter not available for theme application")
        except Exception as e:
            logging.error(f"Failed to apply theme to CustomTkinter: {e}")


# Global theme manager instance
_theme_manager = None

def get_theme_manager() -> ThemeManager:
    """Get global theme manager instance."""
    global _theme_manager
    if _theme_manager is None:
        _theme_manager = ThemeManager()
    return _theme_manager