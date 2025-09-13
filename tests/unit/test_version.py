"""
Unit tests for version information and basic imports.
"""
import pytest
import sys
from pathlib import Path

# Add src to Python path for testing
src_path = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_path))

def test_version_import():
    """Test that we can import the version."""
    import whispa_app
    assert hasattr(whispa_app, '__version__')
    assert whispa_app.__version__ == "2.2.1"

def test_version_format():
    """Test that version follows semantic versioning."""
    import whispa_app
    version_parts = whispa_app.__version__.split('.')
    assert len(version_parts) == 3
    assert all(part.isdigit() for part in version_parts)

def test_package_structure():
    """Test that all expected modules exist."""
    import whispa_app.ui
    import whispa_app.ui.themes
    import whispa_app.ui.components
    import whispa_app.ui.layouts
    import whispa_app.processing
    import whispa_app.models

    # Basic structure verification
    assert whispa_app.ui
    assert whispa_app.ui.themes
    assert whispa_app.ui.components
    assert whispa_app.ui.layouts
    assert whispa_app.processing
    assert whispa_app.models