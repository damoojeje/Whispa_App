"""
Modern layout system for Whispa App.

Provides a responsive, theme-aware layout with improved visual hierarchy.
"""

import tkinter as tk
from typing import Optional, Dict, Any, Callable
import logging

try:
    import customtkinter as ctk
except ImportError:
    ctk = None

from ..themes import get_theme_manager
from ..components.theme_toggle import create_theme_toggle
from ..components.text_panels import create_transcription_panel, create_translation_panel
from ..components.logo import create_header_logo


class ModernMainLayout:
    """Modern main window layout with improved UX and theme support."""

    def __init__(self, parent, callbacks: Optional[Dict[str, Callable]] = None):
        """Initialize modern layout."""
        self.parent = parent
        self.callbacks = callbacks or {}
        self.theme_manager = get_theme_manager()

        # Layout containers
        self.header_frame = None
        self.input_frame = None
        self.action_frame = None
        self.content_frame = None
        self.footer_frame = None

        # UI elements
        self.logo = None
        self.theme_toggle = None
        self.source_var = None
        self.file_entry = None
        self.model_menu = None
        self.transcribe_btn = None
        self.translate_btn = None

        # Text panels
        self.transcription_panel = None
        self.translation_panel = None

        # Current state
        self.current_source = "file"  # file, web, youtube

        self._create_layout()
        self._apply_theme()

        # Register for theme changes
        self.theme_manager.add_theme_change_callback(self._on_theme_changed)

    def _create_layout(self):
        """Create the modern layout structure."""
        # Configure parent grid
        self.parent.grid_columnconfigure(0, weight=1)
        self.parent.grid_rowconfigure(3, weight=1)  # Content area expands

        # Create layout sections
        self._create_header()
        self._create_input_section()
        self._create_action_section()
        self._create_content_section()
        self._create_footer()

    def _create_header(self):
        """Create header with app title and theme toggle."""
        if ctk:
            self.header_frame = ctk.CTkFrame(self.parent)
        else:
            self.header_frame = tk.Frame(self.parent)

        self.header_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        self.header_frame.grid_columnconfigure(1, weight=1)

        # App logo with title
        try:
            self.logo = create_header_logo(self.header_frame)
            self.logo.grid(row=0, column=0, padx=(10, 0), pady=10, sticky="w")
        except Exception as e:
            logging.error(f"Failed to create logo: {e}")
            # Fallback to simple title
            if ctk:
                title_label = ctk.CTkLabel(
                    self.header_frame,
                    text="🎙️ Whispa App",
                    font=("Segoe UI", 18, "bold")
                )
            else:
                title_label = tk.Label(
                    self.header_frame,
                    text="Whispa App",
                    font=("Segoe UI", 18, "bold")
                )
            title_label.grid(row=0, column=0, padx=(10, 0), pady=10, sticky="w")

        # Spacer
        spacer = tk.Frame(self.header_frame, width=1, height=1)
        spacer.grid(row=0, column=1, sticky="ew")

        # Settings button (placeholder)
        if ctk:
            settings_btn = ctk.CTkButton(
                self.header_frame,
                text="⚙️",
                width=40,
                height=40,
                font=("Segoe UI", 14),
                command=self._on_settings
            )
        else:
            settings_btn = tk.Button(
                self.header_frame,
                text="Settings",
                width=8,
                command=self._on_settings
            )
        settings_btn.grid(row=0, column=2, padx=5, pady=10)

        # Help button
        if ctk:
            help_btn = ctk.CTkButton(
                self.header_frame,
                text="❓",
                width=40,
                height=40,
                font=("Segoe UI", 14),
                command=self._on_help
            )
        else:
            help_btn = tk.Button(
                self.header_frame,
                text="Help",
                width=8,
                command=self._on_help
            )
        help_btn.grid(row=0, column=3, padx=5, pady=10)

        # Theme toggle
        self.theme_toggle = create_theme_toggle(
            self.header_frame,
            callback=self._on_theme_toggle
        )
        self.theme_toggle.grid(row=0, column=4, padx=(5, 10), pady=10)

    def _create_input_section(self):
        """Create input source selection and configuration."""
        if ctk:
            self.input_frame = ctk.CTkFrame(self.parent)
        else:
            self.input_frame = tk.Frame(self.parent, relief="raised", bd=1)

        self.input_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        self.input_frame.grid_columnconfigure(1, weight=1)

        # Source selection label
        if ctk:
            source_label = ctk.CTkLabel(
                self.input_frame,
                text="Input Source:",
                font=("Segoe UI", 14, "bold")
            )
        else:
            source_label = tk.Label(
                self.input_frame,
                text="Input Source:",
                font=("Segoe UI", 14, "bold")
            )
        source_label.grid(row=0, column=0, columnspan=4, padx=10, pady=(10, 5), sticky="w")

        # Source selection radio buttons
        self.source_var = tk.StringVar(value="file")

        if ctk:
            file_radio = ctk.CTkRadioButton(
                self.input_frame,
                text="Local File",
                variable=self.source_var,
                value="file",
                command=self._on_source_change
            )
            web_radio = ctk.CTkRadioButton(
                self.input_frame,
                text="Web URL",
                variable=self.source_var,
                value="web",
                command=self._on_source_change
            )
            youtube_radio = ctk.CTkRadioButton(
                self.input_frame,
                text="YouTube",
                variable=self.source_var,
                value="youtube",
                command=self._on_source_change
            )
        else:
            file_radio = tk.Radiobutton(
                self.input_frame,
                text="Local File",
                variable=self.source_var,
                value="file",
                command=self._on_source_change
            )
            web_radio = tk.Radiobutton(
                self.input_frame,
                text="Web URL",
                variable=self.source_var,
                value="web",
                command=self._on_source_change
            )
            youtube_radio = tk.Radiobutton(
                self.input_frame,
                text="YouTube",
                variable=self.source_var,
                value="youtube",
                command=self._on_source_change
            )

        file_radio.grid(row=1, column=0, padx=(10, 5), pady=5, sticky="w")
        web_radio.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        youtube_radio.grid(row=1, column=2, padx=5, pady=5, sticky="w")

        # Input field
        if ctk:
            self.file_entry = ctk.CTkEntry(
                self.input_frame,
                placeholder_text="Select an audio file...",
                font=("Segoe UI", 12)
            )
        else:
            self.file_entry = tk.Entry(
                self.input_frame,
                font=("Segoe UI", 12)
            )
            # Add placeholder text for tkinter
            self.file_entry.insert(0, "Select an audio file...")

        self.file_entry.grid(row=2, column=0, columnspan=2, sticky="ew", padx=(10, 5), pady=5)

        # Browse/Process button
        if ctk:
            self.browse_btn = ctk.CTkButton(
                self.input_frame,
                text="Browse",
                width=100,
                command=self._on_browse
            )
        else:
            self.browse_btn = tk.Button(
                self.input_frame,
                text="Browse",
                width=12,
                command=self._on_browse
            )
        self.browse_btn.grid(row=2, column=2, padx=5, pady=5)

        # Model selection
        if ctk:
            model_label = ctk.CTkLabel(self.input_frame, text="Model:")
            self.model_menu = ctk.CTkOptionMenu(
                self.input_frame,
                values=["tiny", "base", "small", "medium", "large"],
                width=100
            )
        else:
            model_label = tk.Label(self.input_frame, text="Model:")
            self.model_menu = tk.OptionMenu(
                self.input_frame,
                tk.StringVar(value="small"),
                "tiny", "base", "small", "medium", "large"
            )

        model_label.grid(row=2, column=3, padx=(20, 5), pady=5, sticky="e")
        self.model_menu.grid(row=2, column=4, padx=(0, 10), pady=5)

    def _create_action_section(self):
        """Create prominent action buttons."""
        if ctk:
            self.action_frame = ctk.CTkFrame(self.parent)
        else:
            self.action_frame = tk.Frame(self.parent)

        self.action_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=10)
        self.action_frame.grid_columnconfigure(0, weight=1)
        self.action_frame.grid_columnconfigure(1, weight=1)

        # Transcribe button (primary action)
        if ctk:
            self.transcribe_btn = ctk.CTkButton(
                self.action_frame,
                text="🎤 TRANSCRIBE",
                font=("Segoe UI", 16, "bold"),
                height=50,
                command=self._on_transcribe
            )
        else:
            self.transcribe_btn = tk.Button(
                self.action_frame,
                text="TRANSCRIBE",
                font=("Segoe UI", 14, "bold"),
                height=2,
                command=self._on_transcribe
            )

        self.transcribe_btn.grid(row=0, column=0, padx=(0, 5), pady=10, sticky="ew")

        # Translate button (secondary action)
        if ctk:
            self.translate_btn = ctk.CTkButton(
                self.action_frame,
                text="🌍 TRANSLATE",
                font=("Segoe UI", 16, "bold"),
                height=50,
                command=self._on_translate
            )
        else:
            self.translate_btn = tk.Button(
                self.action_frame,
                text="TRANSLATE",
                font=("Segoe UI", 14, "bold"),
                height=2,
                command=self._on_translate
            )

        self.translate_btn.grid(row=0, column=1, padx=(5, 0), pady=10, sticky="ew")

    def _create_content_section(self):
        """Create main content area with enhanced text panels."""
        if ctk:
            self.content_frame = ctk.CTkFrame(self.parent)
        else:
            self.content_frame = tk.Frame(self.parent, relief="sunken", bd=1)

        self.content_frame.grid(row=3, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_columnconfigure(1, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)

        try:
            # Create modern text panels
            self.transcription_panel = create_transcription_panel(self.content_frame)
            self.translation_panel = create_translation_panel(self.content_frame)

            # Grid the panels
            self.transcription_panel.grid(row=0, column=0, padx=(0, 5), pady=5, sticky="nsew")
            self.translation_panel.grid(row=0, column=1, padx=(5, 0), pady=5, sticky="nsew")

        except Exception as e:
            logging.error(f"Failed to create text panels: {e}")
            # Fallback to simple labels
            if ctk:
                left_label = ctk.CTkLabel(
                    self.content_frame,
                    text="Transcription Panel\n(Fallback mode)",
                    font=("Segoe UI", 12)
                )
                right_label = ctk.CTkLabel(
                    self.content_frame,
                    text="Translation Panel\n(Fallback mode)",
                    font=("Segoe UI", 12)
                )
            else:
                left_label = tk.Label(
                    self.content_frame,
                    text="Transcription Panel\n(Fallback mode)",
                    font=("Segoe UI", 12)
                )
                right_label = tk.Label(
                    self.content_frame,
                    text="Translation Panel\n(Fallback mode)",
                    font=("Segoe UI", 12)
                )

            left_label.grid(row=0, column=0, padx=5, pady=10, sticky="nsew")
            right_label.grid(row=0, column=1, padx=5, pady=10, sticky="nsew")

    def _create_footer(self):
        """Create footer with progress and status."""
        if ctk:
            self.footer_frame = ctk.CTkFrame(self.parent)
        else:
            self.footer_frame = tk.Frame(self.parent, relief="raised", bd=1)

        self.footer_frame.grid(row=4, column=0, sticky="ew", padx=10, pady=(0, 10))
        self.footer_frame.grid_columnconfigure(1, weight=1)

        # Progress bar
        if ctk:
            self.progress_bar = ctk.CTkProgressBar(self.footer_frame)
        else:
            # Simple progress indicator for tkinter
            self.progress_bar = tk.Label(self.footer_frame, text="Ready")

        self.progress_bar.grid(row=0, column=0, columnspan=3, sticky="ew", padx=10, pady=(10, 5))

        # Status label
        if ctk:
            self.status_label = ctk.CTkLabel(
                self.footer_frame,
                text="Ready to process audio",
                font=("Segoe UI", 12)
            )
        else:
            self.status_label = tk.Label(
                self.footer_frame,
                text="Ready to process audio",
                font=("Segoe UI", 12)
            )
        self.status_label.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="w")

        # System stats (placeholder)
        if ctk:
            self.stats_label = ctk.CTkLabel(
                self.footer_frame,
                text="CPU: 0% | RAM: 0% | GPU: N/A",
                font=("Segoe UI", 10)
            )
        else:
            self.stats_label = tk.Label(
                self.footer_frame,
                text="CPU: 0% | RAM: 0% | GPU: N/A",
                font=("Segoe UI", 10)
            )
        self.stats_label.grid(row=1, column=2, padx=10, pady=(0, 10), sticky="e")

    def _apply_theme(self):
        """Apply current theme to layout elements."""
        try:
            colors = self.theme_manager.get_theme_colors()

            # Apply CustomTkinter theme if available
            if ctk:
                self.theme_manager.apply_to_customtkinter()

            # Apply additional custom theming here
            # This will be expanded as we add more components

        except Exception as e:
            logging.error(f"Failed to apply theme to layout: {e}")

    def _on_theme_changed(self, old_theme: str, new_theme: str, colors: dict):
        """Handle theme change notification."""
        self._apply_theme()

    def _on_source_change(self):
        """Handle input source change."""
        source = self.source_var.get()

        # Update UI based on source type
        if source == "file":
            if hasattr(self.file_entry, 'configure'):
                if ctk and hasattr(self.file_entry, 'configure'):
                    self.file_entry.configure(placeholder_text="Select an audio file...")
            self.browse_btn.configure(text="Browse")
        elif source == "web":
            if hasattr(self.file_entry, 'configure'):
                if ctk and hasattr(self.file_entry, 'configure'):
                    self.file_entry.configure(placeholder_text="Enter audio file URL...")
            self.browse_btn.configure(text="Validate")
        elif source == "youtube":
            if hasattr(self.file_entry, 'configure'):
                if ctk and hasattr(self.file_entry, 'configure'):
                    self.file_entry.configure(placeholder_text="Enter YouTube URL...")
            self.browse_btn.configure(text="Extract")

        self.current_source = source
        logging.info(f"Input source changed to: {source}")

    # Event handlers (delegate to callbacks)
    def _on_theme_toggle(self, old_theme: str, new_theme: str):
        """Handle theme toggle."""
        if "theme_toggle" in self.callbacks:
            self.callbacks["theme_toggle"](old_theme, new_theme)

    def _on_settings(self):
        """Handle settings button."""
        if "settings" in self.callbacks:
            self.callbacks["settings"]()

    def _on_help(self):
        """Handle help button."""
        if "help" in self.callbacks:
            self.callbacks["help"]()

    def _on_browse(self):
        """Handle browse/validate/extract button."""
        source = self.current_source
        if "browse" in self.callbacks:
            self.callbacks["browse"](source)

    def _on_transcribe(self):
        """Handle transcribe button."""
        if "transcribe" in self.callbacks:
            self.callbacks["transcribe"]()

    def _on_translate(self):
        """Handle translate button."""
        if "translate" in self.callbacks:
            self.callbacks["translate"]()

    def get_input_value(self) -> str:
        """Get current input value."""
        if self.file_entry:
            return self.file_entry.get()
        return ""

    def set_input_value(self, value: str):
        """Set input value."""
        if self.file_entry:
            self.file_entry.delete(0, tk.END)
            self.file_entry.insert(0, value)

    def get_selected_model(self) -> str:
        """Get selected model."""
        if self.model_menu:
            return self.model_menu.get()
        return "small"

    def set_status(self, message: str):
        """Set status message."""
        if self.status_label:
            self.status_label.configure(text=message)

    def set_progress(self, value: float):
        """Set progress value (0.0 to 1.0)."""
        if self.progress_bar:
            if ctk and hasattr(self.progress_bar, 'set'):
                self.progress_bar.set(value)

    # Text panel interaction methods
    def set_transcription(self, text: str):
        """Set transcription text."""
        if self.transcription_panel:
            self.transcription_panel.set_text(text)

    def get_transcription(self) -> str:
        """Get transcription text."""
        if self.transcription_panel:
            return self.transcription_panel.get_text()
        return ""

    def append_transcription(self, text: str):
        """Append to transcription text."""
        if self.transcription_panel:
            self.transcription_panel.append_text(text)

    def clear_transcription(self):
        """Clear transcription text."""
        if self.transcription_panel:
            self.transcription_panel.clear_text()

    def set_translation(self, text: str):
        """Set translation text."""
        if self.translation_panel:
            self.translation_panel.set_text(text)

    def get_translation(self) -> str:
        """Get translation text."""
        if self.translation_panel:
            return self.translation_panel.get_text()
        return ""

    def append_translation(self, text: str):
        """Append to translation text."""
        if self.translation_panel:
            self.translation_panel.append_text(text)

    def clear_translation(self):
        """Clear translation text."""
        if self.translation_panel:
            self.translation_panel.clear_text()

    def set_transcription_status(self, message: str, duration: int = 0):
        """Set transcription panel status."""
        if self.transcription_panel:
            self.transcription_panel.set_status(message, duration)

    def set_translation_status(self, message: str, duration: int = 0):
        """Set translation panel status."""
        if self.translation_panel:
            self.translation_panel.set_status(message, duration)

    def destroy(self):
        """Clean up layout."""
        if self.theme_manager:
            self.theme_manager.remove_theme_change_callback(self._on_theme_changed)

        if self.logo:
            self.logo.destroy()

        if self.theme_toggle:
            self.theme_toggle.destroy()

        if self.transcription_panel:
            self.transcription_panel.destroy()

        if self.translation_panel:
            self.translation_panel.destroy()


def create_modern_layout(parent, callbacks: Optional[Dict[str, Callable]] = None) -> ModernMainLayout:
    """Factory function to create modern layout."""
    return ModernMainLayout(parent, callbacks)