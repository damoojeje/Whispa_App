"""
Modern text panels with action icons for Whispa App.

Provides enhanced transcription and translation panels with save, copy, and export functionality.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional, Callable, Dict, Any
import logging
import json
import threading
from pathlib import Path

try:
    import customtkinter as ctk
except ImportError:
    ctk = None

from ..themes import get_theme_manager


class ModernTextPanel:
    """Modern text panel with action buttons and enhanced functionality."""

    def __init__(self, parent, title: str, placeholder: str = "", panel_type: str = "transcription"):
        """Initialize modern text panel."""
        self.parent = parent
        self.title = title
        self.placeholder = placeholder
        self.panel_type = panel_type
        self.theme_manager = get_theme_manager()

        # Action icons (Unicode characters that work across platforms)
        self.icons = {
            "save": "💾",
            "copy": "📋",
            "export": "📤",
            "clear": "🗑️",
            "expand": "⛶",
            "word_wrap": "📝"
        }

        # Alternative text icons for fallback
        self.text_icons = {
            "save": "Save",
            "copy": "Copy",
            "export": "Export",
            "clear": "Clear",
            "expand": "Full",
            "word_wrap": "Wrap"
        }

        self.frame = None
        self.text_widget = None
        self.toolbar_frame = None
        self.status_label = None
        self.word_count_label = None

        # Text state
        self.content = ""
        self.word_wrap_enabled = True
        self.is_expanded = False

        self._create_panel()
        self._create_toolbar()
        self._create_text_area()
        self._create_status_bar()
        self._apply_theme()

        # Register for theme changes
        self.theme_manager.add_theme_change_callback(self._on_theme_changed)

    def _create_panel(self):
        """Create main panel frame."""
        if ctk:
            self.frame = ctk.CTkFrame(self.parent)
        else:
            self.frame = ttk.LabelFrame(self.parent, text=self.title)

    def _create_toolbar(self):
        """Create toolbar with action buttons."""
        if ctk:
            self.toolbar_frame = ctk.CTkFrame(self.frame)
        else:
            self.toolbar_frame = ttk.Frame(self.frame)

        self.toolbar_frame.pack(fill="x", padx=5, pady=(5, 0))

        # Title label
        title_text = self.title
        if ctk:
            title_label = ctk.CTkLabel(
                self.toolbar_frame,
                text=title_text,
                font=("Segoe UI", 14, "bold")
            )
        else:
            title_label = ttk.Label(
                self.toolbar_frame,
                text=title_text,
                font=("Segoe UI", 12, "bold")
            )
        title_label.pack(side="left", padx=(5, 10))

        # Action buttons frame
        if ctk:
            actions_frame = ctk.CTkFrame(self.toolbar_frame)
        else:
            actions_frame = ttk.Frame(self.toolbar_frame)
        actions_frame.pack(side="right", padx=5)

        # Create action buttons
        self.buttons = {}
        button_configs = [
            ("copy", "Copy text", self._copy_text),
            ("save", "Save to file", self._save_text),
            ("export", "Export options", self._export_text),
            ("word_wrap", "Toggle word wrap", self._toggle_word_wrap),
            ("clear", "Clear text", self._clear_text)
        ]

        for action, tooltip, command in button_configs:
            self._create_action_button(actions_frame, action, tooltip, command)

    def _create_action_button(self, parent, action: str, tooltip: str, command: Callable):
        """Create an action button with icon."""
        try:
            icon = self.icons.get(action, self.text_icons.get(action, action))

            if ctk:
                button = ctk.CTkButton(
                    parent,
                    text=icon,
                    width=30,
                    height=30,
                    font=("Segoe UI Emoji", 12),
                    command=command
                )
            else:
                button = tk.Button(
                    parent,
                    text=icon,
                    width=3,
                    height=1,
                    font=("Segoe UI", 10),
                    command=command
                )

            button.pack(side="left", padx=2)
            self.buttons[action] = button

            # Add tooltip
            self._add_tooltip(button, tooltip)

        except Exception as e:
            logging.error(f"Failed to create action button {action}: {e}")

    def _create_text_area(self):
        """Create main text area with scrollbars."""
        # Text frame
        if ctk:
            text_frame = ctk.CTkFrame(self.frame)
        else:
            text_frame = ttk.Frame(self.frame)
        text_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # Create text widget with scrollbars
        if ctk:
            self.text_widget = ctk.CTkTextbox(
                text_frame,
                wrap="word" if self.word_wrap_enabled else "none",
                height=200,
                font=("Consolas", 11)
            )
            self.text_widget.pack(fill="both", expand=True)
        else:
            # Traditional tkinter with scrollbars
            text_scroll_frame = ttk.Frame(text_frame)
            text_scroll_frame.pack(fill="both", expand=True)

            # Scrollbars
            v_scrollbar = ttk.Scrollbar(text_scroll_frame, orient="vertical")
            h_scrollbar = ttk.Scrollbar(text_scroll_frame, orient="horizontal")

            # Text widget
            self.text_widget = tk.Text(
                text_scroll_frame,
                wrap="word" if self.word_wrap_enabled else "none",
                height=12,
                font=("Consolas", 11),
                yscrollcommand=v_scrollbar.set,
                xscrollcommand=h_scrollbar.set
            )

            # Configure scrollbars
            v_scrollbar.config(command=self.text_widget.yview)
            h_scrollbar.config(command=self.text_widget.xview)

            # Grid layout
            self.text_widget.grid(row=0, column=0, sticky="nsew")
            v_scrollbar.grid(row=0, column=1, sticky="ns")
            h_scrollbar.grid(row=1, column=0, sticky="ew")

            text_scroll_frame.grid_rowconfigure(0, weight=1)
            text_scroll_frame.grid_columnconfigure(0, weight=1)

        # Bind events
        if hasattr(self.text_widget, 'bind'):
            self.text_widget.bind('<KeyRelease>', self._on_text_changed)
            self.text_widget.bind('<Button-1>', self._on_text_changed)

        # Set placeholder if empty
        if self.placeholder:
            self._set_placeholder()

    def _create_status_bar(self):
        """Create status bar with word count and other info."""
        if ctk:
            status_frame = ctk.CTkFrame(self.frame)
        else:
            status_frame = ttk.Frame(self.frame)
        status_frame.pack(fill="x", padx=5, pady=(0, 5))

        # Word count label
        if ctk:
            self.word_count_label = ctk.CTkLabel(
                status_frame,
                text="Words: 0 | Characters: 0",
                font=("Segoe UI", 10)
            )
        else:
            self.word_count_label = ttk.Label(
                status_frame,
                text="Words: 0 | Characters: 0",
                font=("Segoe UI", 9)
            )
        self.word_count_label.pack(side="left", padx=5)

        # Status label
        if ctk:
            self.status_label = ctk.CTkLabel(
                status_frame,
                text="Ready",
                font=("Segoe UI", 10)
            )
        else:
            self.status_label = ttk.Label(
                status_frame,
                text="Ready",
                font=("Segoe UI", 9)
            )
        self.status_label.pack(side="right", padx=5)

    def _set_placeholder(self):
        """Set placeholder text."""
        if not self.get_text().strip():
            self.set_text(self.placeholder)
            # Make placeholder text look different
            if hasattr(self.text_widget, 'tag_configure'):
                self.text_widget.tag_add("placeholder", "1.0", "end")
                self.text_widget.tag_configure("placeholder", foreground="gray")

    def _clear_placeholder(self):
        """Clear placeholder text."""
        if self.get_text() == self.placeholder:
            self.clear_text()

    def _on_text_changed(self, event=None):
        """Handle text changes."""
        threading.Timer(0.1, self._update_word_count).start()

    def _update_word_count(self):
        """Update word and character count."""
        try:
            text = self.get_text()
            if text == self.placeholder:
                words = 0
                chars = 0
            else:
                words = len(text.split())
                chars = len(text)

            count_text = f"Words: {words} | Characters: {chars}"

            if hasattr(self.word_count_label, 'configure'):
                self.word_count_label.configure(text=count_text)

        except Exception as e:
            logging.error(f"Failed to update word count: {e}")

    def _copy_text(self):
        """Copy text to clipboard."""
        try:
            text = self.get_text()
            if text and text != self.placeholder:
                self.parent.clipboard_clear()
                self.parent.clipboard_append(text)
                self.set_status("Text copied to clipboard", duration=3000)
            else:
                self.set_status("No text to copy", duration=2000)
        except Exception as e:
            logging.error(f"Failed to copy text: {e}")
            self.set_status("Copy failed", duration=2000)

    def _save_text(self):
        """Save text to file."""
        try:
            text = self.get_text()
            if not text or text == self.placeholder:
                self.set_status("No text to save", duration=2000)
                return

            # Get file path
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[
                    ("Text files", "*.txt"),
                    ("All files", "*.*")
                ],
                title=f"Save {self.panel_type}"
            )

            if filename:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(text)
                self.set_status(f"Saved to {Path(filename).name}", duration=3000)

        except Exception as e:
            logging.error(f"Failed to save text: {e}")
            self.set_status("Save failed", duration=2000)

    def _export_text(self):
        """Show export options."""
        try:
            text = self.get_text()
            if not text or text == self.placeholder:
                self.set_status("No text to export", duration=2000)
                return

            # Create export dialog
            self._show_export_dialog(text)

        except Exception as e:
            logging.error(f"Failed to export text: {e}")
            self.set_status("Export failed", duration=2000)

    def _show_export_dialog(self, text: str):
        """Show export format dialog."""
        dialog = tk.Toplevel(self.parent)
        dialog.title("Export Options")
        dialog.geometry("300x200")
        dialog.transient(self.parent)
        dialog.grab_set()

        # Center the dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (300 // 2)
        y = (dialog.winfo_screenheight() // 2) - (200 // 2)
        dialog.geometry(f"+{x}+{y}")

        # Export options
        ttk.Label(dialog, text="Select export format:", font=("Segoe UI", 12)).pack(pady=10)

        # Format buttons
        formats = [
            ("Plain Text (.txt)", lambda: self._export_format(text, "txt", dialog)),
            ("JSON (.json)", lambda: self._export_format(text, "json", dialog)),
            ("Rich Text (.rtf)", lambda: self._export_format(text, "rtf", dialog))
        ]

        for format_name, command in formats:
            ttk.Button(dialog, text=format_name, command=command).pack(pady=5, padx=20, fill="x")

        # Close button
        ttk.Button(dialog, text="Cancel", command=dialog.destroy).pack(pady=10)

    def _export_format(self, text: str, format_type: str, dialog):
        """Export text in specified format."""
        try:
            extensions = {"txt": ".txt", "json": ".json", "rtf": ".rtf"}
            filetypes = {
                "txt": [("Text files", "*.txt")],
                "json": [("JSON files", "*.json")],
                "rtf": [("Rich Text files", "*.rtf")]
            }

            filename = filedialog.asksaveasfilename(
                defaultextension=extensions[format_type],
                filetypes=filetypes[format_type] + [("All files", "*.*")],
                title=f"Export as {format_type.upper()}"
            )

            if filename:
                if format_type == "txt":
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(text)
                elif format_type == "json":
                    data = {
                        "type": self.panel_type,
                        "content": text,
                        "word_count": len(text.split()),
                        "char_count": len(text)
                    }
                    with open(filename, 'w', encoding='utf-8') as f:
                        json.dump(data, f, indent=2, ensure_ascii=False)
                elif format_type == "rtf":
                    # Simple RTF format
                    rtf_content = "{\\rtf1\\ansi\\deff0 {\\fonttbl {\\f0 Times New Roman;}} \\f0\\fs24 " + text.replace('\n', '\\par ') + "}"
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(rtf_content)

                self.set_status(f"Exported as {format_type.upper()}", duration=3000)
                dialog.destroy()

        except Exception as e:
            logging.error(f"Failed to export as {format_type}: {e}")
            self.set_status("Export failed", duration=2000)

    def _toggle_word_wrap(self):
        """Toggle word wrap."""
        try:
            self.word_wrap_enabled = not self.word_wrap_enabled

            if ctk and hasattr(self.text_widget, 'configure'):
                self.text_widget.configure(wrap="word" if self.word_wrap_enabled else "none")
            elif hasattr(self.text_widget, 'config'):
                self.text_widget.config(wrap="word" if self.word_wrap_enabled else "none")

            status = "Word wrap enabled" if self.word_wrap_enabled else "Word wrap disabled"
            self.set_status(status, duration=2000)

        except Exception as e:
            logging.error(f"Failed to toggle word wrap: {e}")

    def _clear_text(self):
        """Clear all text."""
        try:
            if messagebox.askyesno("Clear Text", "Are you sure you want to clear all text?"):
                self.clear_text()
                self.set_status("Text cleared", duration=2000)
        except Exception as e:
            logging.error(f"Failed to clear text: {e}")

    def _add_tooltip(self, widget, text: str):
        """Add tooltip to widget."""
        def on_enter(event):
            tooltip = tk.Toplevel()
            tooltip.wm_overrideredirect(True)
            tooltip.wm_geometry(f"+{event.x_root+10}+{event.y_root+10}")
            label = tk.Label(tooltip, text=text, background="lightyellow", font=("Arial", 9))
            label.pack()
            widget.tooltip = tooltip

        def on_leave(event):
            if hasattr(widget, 'tooltip'):
                widget.tooltip.destroy()
                del widget.tooltip

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def _apply_theme(self):
        """Apply current theme to panel."""
        try:
            colors = self.theme_manager.get_theme_colors()

            if ctk:
                # CustomTkinter handles theming automatically
                pass
            else:
                # Apply colors to tkinter widgets
                bg_color = colors.get("bg_primary", "#ffffff")
                text_color = colors.get("text_primary", "#000000")

                if hasattr(self.text_widget, 'config'):
                    self.text_widget.config(
                        bg=bg_color,
                        fg=text_color,
                        insertbackground=text_color
                    )

        except Exception as e:
            logging.error(f"Failed to apply theme: {e}")

    def _on_theme_changed(self, old_theme: str, new_theme: str, colors: dict):
        """Handle theme change."""
        self._apply_theme()

    # Public API methods
    def get_text(self) -> str:
        """Get current text content."""
        try:
            if ctk and hasattr(self.text_widget, 'get'):
                return self.text_widget.get("1.0", "end-1c")
            elif hasattr(self.text_widget, 'get'):
                return self.text_widget.get("1.0", "end-1c")
            return ""
        except Exception:
            return ""

    def set_text(self, text: str):
        """Set text content."""
        try:
            if ctk and hasattr(self.text_widget, 'delete'):
                self.text_widget.delete("1.0", "end")
                self.text_widget.insert("1.0", text)
            elif hasattr(self.text_widget, 'delete'):
                self.text_widget.delete("1.0", "end")
                self.text_widget.insert("1.0", text)

            self.content = text
            self._update_word_count()

        except Exception as e:
            logging.error(f"Failed to set text: {e}")

    def append_text(self, text: str):
        """Append text to current content."""
        try:
            current = self.get_text()
            if current == self.placeholder:
                self.set_text(text)
            else:
                self.set_text(current + text)
        except Exception as e:
            logging.error(f"Failed to append text: {e}")

    def clear_text(self):
        """Clear all text."""
        try:
            if ctk and hasattr(self.text_widget, 'delete'):
                self.text_widget.delete("1.0", "end")
            elif hasattr(self.text_widget, 'delete'):
                self.text_widget.delete("1.0", "end")

            self.content = ""
            self._update_word_count()
            self._set_placeholder()

        except Exception as e:
            logging.error(f"Failed to clear text: {e}")

    def set_status(self, message: str, duration: int = 0):
        """Set status message."""
        try:
            if hasattr(self.status_label, 'configure'):
                self.status_label.configure(text=message)

            if duration > 0:
                self.parent.after(duration, lambda: self.set_status("Ready"))

        except Exception as e:
            logging.error(f"Failed to set status: {e}")

    def pack(self, **kwargs):
        """Pack the panel."""
        if self.frame:
            self.frame.pack(**kwargs)

    def grid(self, **kwargs):
        """Grid the panel."""
        if self.frame:
            self.frame.grid(**kwargs)

    def destroy(self):
        """Clean up the panel."""
        if self.theme_manager:
            self.theme_manager.remove_theme_change_callback(self._on_theme_changed)

        if self.frame:
            self.frame.destroy()


def create_transcription_panel(parent) -> ModernTextPanel:
    """Create a transcription panel."""
    return ModernTextPanel(
        parent,
        title="Transcription",
        placeholder="Transcribed text will appear here...",
        panel_type="transcription"
    )


def create_translation_panel(parent) -> ModernTextPanel:
    """Create a translation panel."""
    return ModernTextPanel(
        parent,
        title="Translation",
        placeholder="Translated text will appear here...",
        panel_type="translation"
    )