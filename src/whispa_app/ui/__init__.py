"""
UI components for Whispa App.
"""

# Lazy imports to avoid dependency issues during development
def get_legacy_ui_builders():
    """Get legacy UI builders (requires customtkinter)."""
    from .header import build_header
    from .file_input import build_file_input
    from .panels import build_panels
    return build_header, build_file_input, build_panels

# For backward compatibility, attempt import but don't fail
try:
    from .header import build_header
    from .file_input import build_file_input
    from .panels import build_panels
    __all__ = ["build_header", "build_file_input", "build_panels"]
except ImportError:
    # Dependencies not available - this is OK for testing/development
    build_header = None
    build_file_input = None
    build_panels = None
    __all__ = []
