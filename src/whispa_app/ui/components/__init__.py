"""
Enhanced UI components for Whispa App.

Modern, reusable UI components with theme support.
"""

# Lazy imports to avoid dependency issues during development
def get_component_builders():
    """Get component builders (requires customtkinter)."""
    from .theme_toggle import create_theme_toggle, ThemeToggleButton
    from .text_panels import (
        ModernTextPanel,
        create_transcription_panel,
        create_translation_panel
    )
    return {
        'theme_toggle': create_theme_toggle,
        'ThemeToggleButton': ThemeToggleButton,
        'ModernTextPanel': ModernTextPanel,
        'transcription_panel': create_transcription_panel,
        'translation_panel': create_translation_panel
    }

# For backward compatibility, attempt import but don't fail
try:
    from .theme_toggle import create_theme_toggle, ThemeToggleButton
    from .text_panels import (
        ModernTextPanel,
        create_transcription_panel,
        create_translation_panel
    )
    from .logo import (
        WhispaLogo,
        AnimatedLogo,
        create_logo,
        create_header_logo,
        create_favicon_logo
    )
    __all__ = [
        "create_theme_toggle",
        "ThemeToggleButton",
        "ModernTextPanel",
        "create_transcription_panel",
        "create_translation_panel",
        "WhispaLogo",
        "AnimatedLogo",
        "create_logo",
        "create_header_logo",
        "create_favicon_logo"
    ]
except ImportError:
    # Dependencies not available - this is OK for testing/development
    create_theme_toggle = None
    ThemeToggleButton = None
    ModernTextPanel = None
    create_transcription_panel = None
    create_translation_panel = None
    WhispaLogo = None
    AnimatedLogo = None
    create_logo = None
    create_header_logo = None
    create_favicon_logo = None
    __all__ = []