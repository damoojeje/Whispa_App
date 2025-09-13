"""
Color scheme definitions and utilities for Whispa App themes.

Provides standardized color palettes and utility functions for theme management.
"""

from typing import Dict, Tuple, Union


class ColorScheme:
    """Represents a complete color scheme with utility methods."""

    def __init__(self, colors: Dict[str, str]):
        """Initialize color scheme with color dictionary."""
        self.colors = colors.copy()

    def get(self, color_name: str, default: str = "#000000") -> str:
        """Get color by name with optional default."""
        return self.colors.get(color_name, default)

    def __getitem__(self, key: str) -> str:
        """Allow dictionary-style access to colors."""
        return self.colors[key]

    def __contains__(self, key: str) -> bool:
        """Check if color exists in scheme."""
        return key in self.colors

    def copy(self) -> "ColorScheme":
        """Create a copy of this color scheme."""
        return ColorScheme(self.colors)

    def with_alpha(self, color_name: str, alpha: float) -> str:
        """Get color with specified alpha transparency (0.0-1.0)."""
        color = self.get(color_name)
        if color.startswith('#'):
            # Convert hex to rgba
            hex_color = color.lstrip('#')
            if len(hex_color) == 6:
                r = int(hex_color[0:2], 16)
                g = int(hex_color[2:4], 16)
                b = int(hex_color[4:6], 16)
                return f"rgba({r}, {g}, {b}, {alpha})"
        return color


# Predefined color schemes
LIGHT_SCHEME = ColorScheme({
    # Background colors
    "bg_primary": "#ffffff",
    "bg_secondary": "#f8f9fa",
    "bg_tertiary": "#e9ecef",
    "bg_panel": "#fafafa",
    "bg_input": "#ffffff",
    "bg_button": "#0078d4",
    "bg_button_hover": "#106ebe",
    "bg_button_active": "#005a9e",

    # Text colors
    "text_primary": "#212529",
    "text_secondary": "#6c757d",
    "text_muted": "#868e96",
    "text_inverse": "#ffffff",
    "text_button": "#ffffff",

    # Accent colors
    "accent_primary": "#0078d4",    # Microsoft Blue
    "accent_secondary": "#005a9e",
    "accent_tertiary": "#40e0d0",   # Turquoise for audio visualization

    # Status colors
    "success": "#28a745",
    "warning": "#ffc107",
    "error": "#dc3545",
    "info": "#17a2b8",

    # Border and separator colors
    "border": "#dee2e6",
    "border_light": "#e9ecef",
    "border_dark": "#adb5bd",
    "separator": "#e9ecef",

    # Special UI colors
    "shadow": "rgba(0, 0, 0, 0.1)",
    "overlay": "rgba(0, 0, 0, 0.5)",
    "highlight": "#e3f2fd",
    "selection": "#cce7ff",

    # Audio visualization colors
    "audio_wave_1": "#0078d4",
    "audio_wave_2": "#40e0d0",
    "audio_wave_3": "#00ced1",
    "audio_inactive": "#e9ecef"
})

DARK_SCHEME = ColorScheme({
    # Background colors
    "bg_primary": "#1e1e1e",
    "bg_secondary": "#2d2d30",
    "bg_tertiary": "#3e3e42",
    "bg_panel": "#252526",
    "bg_input": "#3c3c3c",
    "bg_button": "#0078d4",
    "bg_button_hover": "#106ebe",
    "bg_button_active": "#005a9e",

    # Text colors
    "text_primary": "#ffffff",
    "text_secondary": "#cccccc",
    "text_muted": "#969696",
    "text_inverse": "#000000",
    "text_button": "#ffffff",

    # Accent colors
    "accent_primary": "#0078d4",
    "accent_secondary": "#106ebe",
    "accent_tertiary": "#40e0d0",

    # Status colors
    "success": "#107c10",
    "warning": "#ffb900",
    "error": "#d13438",
    "info": "#0078d4",

    # Border and separator colors
    "border": "#484848",
    "border_light": "#404040",
    "border_dark": "#5a5a5a",
    "separator": "#404040",

    # Special UI colors
    "shadow": "rgba(0, 0, 0, 0.3)",
    "overlay": "rgba(0, 0, 0, 0.7)",
    "highlight": "#264f78",
    "selection": "#264f78",

    # Audio visualization colors
    "audio_wave_1": "#0078d4",
    "audio_wave_2": "#40e0d0",
    "audio_wave_3": "#00ced1",
    "audio_inactive": "#404040"
})


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """Convert hex color to RGB tuple."""
    hex_color = hex_color.lstrip('#')
    if len(hex_color) != 6:
        raise ValueError(f"Invalid hex color: {hex_color}")

    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """Convert RGB values to hex color."""
    return f"#{r:02x}{g:02x}{b:02x}"


def lighten_color(hex_color: str, factor: float = 0.2) -> str:
    """Lighten a hex color by the specified factor (0.0-1.0)."""
    r, g, b = hex_to_rgb(hex_color)

    r = min(255, int(r + (255 - r) * factor))
    g = min(255, int(g + (255 - g) * factor))
    b = min(255, int(b + (255 - b) * factor))

    return rgb_to_hex(r, g, b)


def darken_color(hex_color: str, factor: float = 0.2) -> str:
    """Darken a hex color by the specified factor (0.0-1.0)."""
    r, g, b = hex_to_rgb(hex_color)

    r = max(0, int(r * (1 - factor)))
    g = max(0, int(g * (1 - factor)))
    b = max(0, int(b * (1 - factor)))

    return rgb_to_hex(r, g, b)


def blend_colors(color1: str, color2: str, ratio: float = 0.5) -> str:
    """Blend two hex colors with specified ratio (0.0 = color1, 1.0 = color2)."""
    r1, g1, b1 = hex_to_rgb(color1)
    r2, g2, b2 = hex_to_rgb(color2)

    r = int(r1 * (1 - ratio) + r2 * ratio)
    g = int(g1 * (1 - ratio) + g2 * ratio)
    b = int(b1 * (1 - ratio) + b2 * ratio)

    return rgb_to_hex(r, g, b)


def get_contrast_color(hex_color: str) -> str:
    """Get high contrast color (black or white) for given background color."""
    r, g, b = hex_to_rgb(hex_color)

    # Calculate luminance using relative luminance formula
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255

    # Return white for dark backgrounds, black for light backgrounds
    return "#ffffff" if luminance < 0.5 else "#000000"


def validate_hex_color(hex_color: str) -> bool:
    """Validate if string is a valid hex color."""
    if not hex_color.startswith('#'):
        return False

    hex_part = hex_color[1:]
    if len(hex_part) not in (3, 6):
        return False

    try:
        int(hex_part, 16)
        return True
    except ValueError:
        return False