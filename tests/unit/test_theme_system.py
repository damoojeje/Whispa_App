"""
Unit tests for the theme management system.
"""
import pytest
import sys
import tempfile
import json
from pathlib import Path

# Add src to Python path for testing
src_path = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_path))

from whispa_app.ui.themes import (
    ThemeManager,
    get_theme_manager,
    ColorScheme,
    LIGHT_SCHEME,
    DARK_SCHEME,
    hex_to_rgb,
    rgb_to_hex,
    lighten_color,
    darken_color,
    validate_hex_color
)


class TestThemeManager:
    """Test cases for ThemeManager class."""

    def test_theme_manager_initialization(self):
        """Test theme manager initializes correctly."""
        with tempfile.TemporaryDirectory() as temp_dir:
            tm = ThemeManager(config_dir=Path(temp_dir))
            assert tm.current_theme in ["auto", "light", "dark"]
            assert tm.config_dir == Path(temp_dir)

    def test_available_themes(self):
        """Test getting available themes."""
        tm = ThemeManager()
        themes = tm.get_available_themes()
        assert "light" in themes
        assert "dark" in themes
        assert "auto" in themes

    def test_theme_colors(self):
        """Test getting theme colors."""
        tm = ThemeManager()

        # Test light theme colors
        light_colors = tm.get_theme_colors("light")
        assert light_colors["bg_primary"] == "#ffffff"
        assert light_colors["text_primary"] == "#000000"

        # Test dark theme colors
        dark_colors = tm.get_theme_colors("dark")
        assert dark_colors["bg_primary"] == "#1e1e1e"
        assert dark_colors["text_primary"] == "#ffffff"

    def test_set_theme(self):
        """Test setting themes."""
        with tempfile.TemporaryDirectory() as temp_dir:
            tm = ThemeManager(config_dir=Path(temp_dir))

            # Test valid theme
            result = tm.set_theme("dark", save=False)
            assert result is True
            assert tm.get_current_theme() == "dark"

            # Test invalid theme
            result = tm.set_theme("invalid_theme", save=False)
            assert result is False

    def test_toggle_theme(self):
        """Test theme toggling."""
        with tempfile.TemporaryDirectory() as temp_dir:
            tm = ThemeManager(config_dir=Path(temp_dir))

            # Set to light and toggle
            tm.set_theme("light", save=False)
            new_theme = tm.toggle_theme()
            assert new_theme == "dark"
            assert tm.get_current_theme() == "dark"

            # Toggle back
            new_theme = tm.toggle_theme()
            assert new_theme == "light"
            assert tm.get_current_theme() == "light"

    def test_theme_persistence(self):
        """Test theme preference persistence."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_dir = Path(temp_dir)

            # Create theme manager and set theme
            tm1 = ThemeManager(config_dir=config_dir)
            tm1.set_theme("dark", save=True)

            # Create new theme manager and verify theme persisted
            tm2 = ThemeManager(config_dir=config_dir)
            assert tm2.get_current_theme() == "dark"

    def test_theme_callbacks(self):
        """Test theme change callbacks."""
        tm = ThemeManager()
        callback_called = False
        callback_args = None

        def test_callback(old_theme, new_theme, colors):
            nonlocal callback_called, callback_args
            callback_called = True
            callback_args = (old_theme, new_theme, colors)

        tm.add_theme_change_callback(test_callback)
        tm.set_theme("dark", save=False)

        assert callback_called is True
        assert callback_args[1] == "dark"
        assert isinstance(callback_args[2], dict)

    def test_customtkinter_appearance(self):
        """Test CustomTkinter appearance mode generation."""
        tm = ThemeManager()

        tm.set_theme("light", save=False)
        assert tm.get_customtkinter_appearance() == "light"

        tm.set_theme("dark", save=False)
        assert tm.get_customtkinter_appearance() == "dark"

        tm.set_theme("auto", save=False)
        assert tm.get_customtkinter_appearance() == "system"


class TestColorScheme:
    """Test cases for ColorScheme class."""

    def test_color_scheme_creation(self):
        """Test creating color scheme."""
        colors = {"primary": "#ff0000", "secondary": "#00ff00"}
        scheme = ColorScheme(colors)

        assert scheme.get("primary") == "#ff0000"
        assert scheme.get("secondary") == "#00ff00"
        assert scheme.get("nonexistent", "#default") == "#default"

    def test_color_scheme_dict_access(self):
        """Test dictionary-style access."""
        colors = {"primary": "#ff0000"}
        scheme = ColorScheme(colors)

        assert scheme["primary"] == "#ff0000"
        assert "primary" in scheme
        assert "nonexistent" not in scheme

    def test_predefined_schemes(self):
        """Test predefined color schemes."""
        # Test light scheme
        assert LIGHT_SCHEME.get("bg_primary") == "#ffffff"
        assert LIGHT_SCHEME.get("text_primary") == "#212529"

        # Test dark scheme
        assert DARK_SCHEME.get("bg_primary") == "#1e1e1e"
        assert DARK_SCHEME.get("text_primary") == "#ffffff"


class TestColorUtilities:
    """Test cases for color utility functions."""

    def test_hex_to_rgb(self):
        """Test hex to RGB conversion."""
        assert hex_to_rgb("#ff0000") == (255, 0, 0)
        assert hex_to_rgb("#00ff00") == (0, 255, 0)
        assert hex_to_rgb("#0000ff") == (0, 0, 255)
        assert hex_to_rgb("#ffffff") == (255, 255, 255)
        assert hex_to_rgb("#000000") == (0, 0, 0)

    def test_rgb_to_hex(self):
        """Test RGB to hex conversion."""
        assert rgb_to_hex(255, 0, 0) == "#ff0000"
        assert rgb_to_hex(0, 255, 0) == "#00ff00"
        assert rgb_to_hex(0, 0, 255) == "#0000ff"
        assert rgb_to_hex(255, 255, 255) == "#ffffff"
        assert rgb_to_hex(0, 0, 0) == "#000000"

    def test_lighten_color(self):
        """Test color lightening."""
        # Test lightening black
        lightened = lighten_color("#000000", 0.5)
        r, g, b = hex_to_rgb(lightened)
        assert r > 0 and g > 0 and b > 0

        # Test lightening already light color
        lightened = lighten_color("#ffffff", 0.5)
        assert lightened == "#ffffff"

    def test_darken_color(self):
        """Test color darkening."""
        # Test darkening white
        darkened = darken_color("#ffffff", 0.5)
        r, g, b = hex_to_rgb(darkened)
        assert r < 255 and g < 255 and b < 255

        # Test darkening already dark color
        darkened = darken_color("#000000", 0.5)
        assert darkened == "#000000"

    def test_validate_hex_color(self):
        """Test hex color validation."""
        # Valid colors
        assert validate_hex_color("#ff0000") is True
        assert validate_hex_color("#fff") is True
        assert validate_hex_color("#123456") is True

        # Invalid colors
        assert validate_hex_color("ff0000") is False  # Missing #
        assert validate_hex_color("#gg0000") is False  # Invalid hex
        assert validate_hex_color("#ff00") is False    # Wrong length
        assert validate_hex_color("") is False         # Empty string


class TestGlobalThemeManager:
    """Test cases for global theme manager."""

    def test_global_theme_manager(self):
        """Test global theme manager singleton."""
        tm1 = get_theme_manager()
        tm2 = get_theme_manager()
        assert tm1 is tm2  # Should be same instance


def test_theme_system_integration():
    """Integration test for the complete theme system."""
    # Test that all components work together
    tm = get_theme_manager()

    # Test theme switching with callbacks
    themes_seen = []

    def track_theme_changes(old, new, colors):
        themes_seen.append((old, new))

    tm.add_theme_change_callback(track_theme_changes)

    # Switch themes
    tm.set_theme("light", save=False)
    tm.set_theme("dark", save=False)
    tm.set_theme("auto", save=False)

    # Verify callbacks were called
    assert len(themes_seen) >= 2
    assert any("dark" in change for change in themes_seen)

    # Test color schemes work with theme manager
    light_colors = tm.get_theme_colors("light")
    dark_colors = tm.get_theme_colors("dark")

    assert light_colors != dark_colors
    assert "bg_primary" in light_colors
    assert "bg_primary" in dark_colors