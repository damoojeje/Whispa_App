"""
Theme toggle component for Whispa App.

Provides a modern theme switching button with smooth transitions.
"""

import tkinter as tk
from typing import Optional, Callable
import logging

try:
    import customtkinter as ctk
except ImportError:
    ctk = None

from ..themes import get_theme_manager


class ThemeToggleButton:
    """Modern theme toggle button with icons and smooth transitions."""

    def __init__(self, parent, callback: Optional[Callable] = None):
        """Initialize theme toggle button."""
        self.parent = parent
        self.callback = callback
        self.theme_manager = get_theme_manager()

        # Theme icons (using Unicode characters that work across platforms)
        self.icons = {
            "light": "☀️",  # Sun icon for light mode
            "dark": "🌙",   # Moon icon for dark mode
            "auto": "🔄"    # Cycle icon for auto mode
        }

        # Alternative text-based icons if Unicode not supported
        self.text_icons = {
            "light": "☀",
            "dark": "☾",
            "auto": "↻"
        }

        self.button = None
        self.tooltip = None
        self._create_button()
        self._update_button_appearance()

        # Register for theme change notifications
        self.theme_manager.add_theme_change_callback(self._on_theme_changed)

    def _create_button(self):
        """Create the theme toggle button."""
        try:
            if ctk:
                self.button = ctk.CTkButton(
                    self.parent,
                    text=self._get_current_icon(),
                    width=40,
                    height=40,
                    font=("Segoe UI Emoji", 16),
                    command=self._toggle_theme
                )
            else:
                # Fallback to tkinter
                self.button = tk.Button(
                    self.parent,
                    text=self._get_current_icon(),
                    width=3,
                    height=1,
                    font=("Segoe UI", 12),
                    command=self._toggle_theme
                )
        except Exception as e:
            logging.error(f"Failed to create theme toggle button: {e}")
            # Minimal fallback
            self.button = tk.Button(
                self.parent,
                text="Theme",
                command=self._toggle_theme
            )

        self._create_tooltip()

    def _create_tooltip(self):
        """Create tooltip for the theme button."""
        if self.button:
            self.tooltip = ToolTip(self.button, self._get_tooltip_text())

    def _get_current_icon(self) -> str:
        """Get icon for current theme."""
        current_theme = self.theme_manager.get_current_theme()

        # Try Unicode emoji first
        try:
            icon = self.icons.get(current_theme, self.icons["auto"])
            # Test if the icon can be displayed
            test_label = tk.Label(self.parent)
            test_label.config(text=icon, font=("Segoe UI Emoji", 16))
            test_label.destroy()
            return icon
        except Exception:
            # Fall back to text icons
            return self.text_icons.get(current_theme, self.text_icons["auto"])

    def _get_tooltip_text(self) -> str:
        """Get tooltip text for current theme."""
        current_theme = self.theme_manager.get_current_theme()
        theme_names = {
            "light": "Light Mode",
            "dark": "Dark Mode",
            "auto": "Auto (System)"
        }

        current_name = theme_names.get(current_theme, "Unknown")
        return f"Current: {current_name}\nClick to cycle themes"

    def _toggle_theme(self):
        """Handle theme toggle button click."""
        try:
            # Cycle through themes: auto -> light -> dark -> auto
            current = self.theme_manager.get_current_theme()

            if current == "auto":
                new_theme = "light"
            elif current == "light":
                new_theme = "dark"
            else:  # dark or unknown
                new_theme = "auto"

            # Set new theme
            self.theme_manager.set_theme(new_theme)

            # Update button appearance
            self._update_button_appearance()

            # Call external callback if provided
            if self.callback:
                self.callback(current, new_theme)

            logging.info(f"Theme toggled from {current} to {new_theme}")

        except Exception as e:
            logging.error(f"Theme toggle failed: {e}")

    def _update_button_appearance(self):
        """Update button appearance for current theme."""
        if not self.button:
            return

        try:
            # Update icon
            new_icon = self._get_current_icon()
            self.button.configure(text=new_icon)

            # Update colors if using CustomTkinter
            if ctk and isinstance(self.button, ctk.CTkButton):
                colors = self.theme_manager.get_theme_colors()
                # CustomTkinter handles theme colors automatically
                pass

            # Update tooltip
            if self.tooltip:
                self.tooltip.text = self._get_tooltip_text()

        except Exception as e:
            logging.error(f"Failed to update theme button appearance: {e}")

    def _on_theme_changed(self, old_theme: str, new_theme: str, colors: dict):
        """Handle theme change notification."""
        self._update_button_appearance()

    def pack(self, **kwargs):
        """Pack the button widget."""
        if self.button:
            self.button.pack(**kwargs)

    def grid(self, **kwargs):
        """Grid the button widget."""
        if self.button:
            self.button.grid(**kwargs)

    def place(self, **kwargs):
        """Place the button widget."""
        if self.button:
            self.button.place(**kwargs)

    def destroy(self):
        """Clean up the button and remove callbacks."""
        if self.theme_manager:
            self.theme_manager.remove_theme_change_callback(self._on_theme_changed)

        if self.tooltip:
            self.tooltip.destroy()

        if self.button:
            self.button.destroy()


class ToolTip:
    """Simple tooltip implementation for theme button."""

    def __init__(self, widget, text: str):
        self.widget = widget
        self.text = text
        self.tipwindow = None

        # Bind events
        self.widget.bind("<Enter>", self._on_enter)
        self.widget.bind("<Leave>", self._on_leave)
        self.widget.bind("<ButtonPress>", self._on_leave)

    def _on_enter(self, event=None):
        """Show tooltip on mouse enter."""
        self._show_tooltip()

    def _on_leave(self, event=None):
        """Hide tooltip on mouse leave."""
        self._hide_tooltip()

    def _show_tooltip(self):
        """Display the tooltip."""
        if self.tipwindow or not self.text:
            return

        x = self.widget.winfo_rootx() + 25
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5

        self.tipwindow = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")

        label = tk.Label(
            tw,
            text=self.text,
            justify="left",
            background="#ffffe0",
            relief="solid",
            borderwidth=1,
            font=("Arial", 10)
        )
        label.pack(ipadx=2, ipady=2)

    def _hide_tooltip(self):
        """Hide the tooltip."""
        if self.tipwindow:
            self.tipwindow.destroy()
        self.tipwindow = None

    def destroy(self):
        """Clean up tooltip."""
        self._hide_tooltip()


def create_theme_toggle(parent, callback: Optional[Callable] = None) -> ThemeToggleButton:
    """Factory function to create a theme toggle button."""
    return ThemeToggleButton(parent, callback)