"""
Theme management system for Whispa App.

Provides light/dark theme support with persistent settings and smooth transitions.
"""

from .theme_manager import ThemeManager, get_theme_manager
from .color_schemes import (
    ColorScheme,
    LIGHT_SCHEME,
    DARK_SCHEME,
    hex_to_rgb,
    rgb_to_hex,
    lighten_color,
    darken_color,
    blend_colors,
    get_contrast_color,
    validate_hex_color
)

__all__ = [
    "ThemeManager",
    "get_theme_manager",
    "ColorScheme",
    "LIGHT_SCHEME",
    "DARK_SCHEME",
    "hex_to_rgb",
    "rgb_to_hex",
    "lighten_color",
    "darken_color",
    "blend_colors",
    "get_contrast_color",
    "validate_hex_color"
]