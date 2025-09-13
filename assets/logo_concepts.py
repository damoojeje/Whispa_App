"""
Logo concepts and generation for Whispa App.

Creates modern, scalable logo designs using Python graphics libraries.
"""

import tkinter as tk
from tkinter import ttk
import math
from typing import Tuple, List, Optional
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import customtkinter as ctk
except ImportError:
    ctk = None


class WhispaLogoGenerator:
    """Generate modern logo concepts for Whispa App."""

    def __init__(self):
        """Initialize logo generator."""
        self.primary_color = "#2196F3"  # Modern blue
        self.secondary_color = "#FF6B35"  # Accent orange
        self.dark_color = "#1a1a1a"
        self.light_color = "#ffffff"

        # Logo concepts
        self.concepts = {
            "wave_mic": "Sound wave with microphone",
            "speech_bubble": "Modern speech bubble design",
            "audio_spiral": "Audio wave spiral",
            "voice_circle": "Voice circle with sound waves",
            "minimalist": "Minimalist W with audio bars"
        }

    def create_wave_mic_logo(self, size: int = 256, theme: str = "light") -> str:
        """Create wave with microphone logo concept."""
        if not PIL_AVAILABLE:
            return self._create_text_logo("🎙️", size)

        # Colors based on theme
        bg_color = self.light_color if theme == "light" else self.dark_color
        primary = self.primary_color
        secondary = self.secondary_color

        # Create image
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        center_x, center_y = size // 2, size // 2

        # Draw microphone base
        mic_width = size // 8
        mic_height = size // 3
        mic_x = center_x - mic_width // 2
        mic_y = center_y - mic_height // 2

        # Microphone body
        draw.rounded_rectangle(
            [mic_x, mic_y, mic_x + mic_width, mic_y + mic_height],
            radius=mic_width // 4,
            fill=primary,
            outline=None
        )

        # Microphone grille
        grille_lines = 6
        for i in range(grille_lines):
            y = mic_y + (i + 1) * mic_height // (grille_lines + 1)
            draw.line(
                [mic_x + mic_width // 4, y, mic_x + 3 * mic_width // 4, y],
                fill=bg_color,
                width=2
            )

        # Sound waves
        wave_count = 3
        for i in range(wave_count):
            radius = (i + 2) * size // 12
            thickness = max(1, size // 64)

            # Left side waves
            draw.arc(
                [center_x - radius, center_y - radius//2,
                 center_x, center_y + radius//2],
                start=270, end=90,
                fill=secondary,
                width=thickness
            )

            # Right side waves
            draw.arc(
                [center_x, center_y - radius//2,
                 center_x + radius, center_y + radius//2],
                start=90, end=270,
                fill=secondary,
                width=thickness
            )

        return self._save_logo(img, "wave_mic", theme)

    def create_speech_bubble_logo(self, size: int = 256, theme: str = "light") -> str:
        """Create modern speech bubble logo."""
        if not PIL_AVAILABLE:
            return self._create_text_logo("💬", size)

        bg_color = self.light_color if theme == "light" else self.dark_color
        primary = self.primary_color
        secondary = self.secondary_color

        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Bubble dimensions
        bubble_size = int(size * 0.7)
        bubble_x = (size - bubble_size) // 2
        bubble_y = (size - bubble_size) // 2 - size // 16

        # Main bubble
        draw.rounded_rectangle(
            [bubble_x, bubble_y, bubble_x + bubble_size, bubble_y + bubble_size],
            radius=bubble_size // 6,
            fill=primary,
            outline=None
        )

        # Bubble tail
        tail_size = size // 12
        tail_x = bubble_x + bubble_size // 4
        tail_y = bubble_y + bubble_size

        draw.polygon([
            (tail_x, tail_y),
            (tail_x + tail_size, tail_y + tail_size),
            (tail_x + tail_size * 2, tail_y)
        ], fill=primary)

        # Sound wave lines inside bubble
        lines = 4
        line_width = bubble_size // 8
        line_height = 3

        for i in range(lines):
            y = bubble_y + (i + 1) * bubble_size // (lines + 1)
            x_start = bubble_x + bubble_size // 4
            x_end = x_start + line_width * (0.6 + 0.4 * (i % 2))

            draw.rounded_rectangle(
                [x_start, y - line_height//2, x_end, y + line_height//2],
                radius=line_height//2,
                fill=secondary
            )

        return self._save_logo(img, "speech_bubble", theme)

    def create_audio_spiral_logo(self, size: int = 256, theme: str = "light") -> str:
        """Create audio wave spiral logo."""
        if not PIL_AVAILABLE:
            return self._create_text_logo("🌀", size)

        primary = self.primary_color
        secondary = self.secondary_color

        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        center_x, center_y = size // 2, size // 2

        # Create spiral pattern
        points = []
        turns = 3
        points_per_turn = 30

        for i in range(turns * points_per_turn):
            angle = (i / points_per_turn) * 2 * math.pi
            radius = (i / (turns * points_per_turn)) * size // 3

            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            points.append((x, y))

        # Draw spiral with varying thickness
        for i in range(len(points) - 1):
            thickness = max(1, int(6 * (i / len(points))))
            color = primary if i % 3 == 0 else secondary

            draw.line([points[i], points[i + 1]], fill=color, width=thickness)

        # Central microphone dot
        dot_radius = size // 20
        draw.ellipse(
            [center_x - dot_radius, center_y - dot_radius,
             center_x + dot_radius, center_y + dot_radius],
            fill=secondary
        )

        return self._save_logo(img, "audio_spiral", theme)

    def create_voice_circle_logo(self, size: int = 256, theme: str = "light") -> str:
        """Create voice circle with sound waves."""
        if not PIL_AVAILABLE:
            return self._create_text_logo("⭕", size)

        primary = self.primary_color
        secondary = self.secondary_color

        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        center_x, center_y = size // 2, size // 2

        # Outer circle
        outer_radius = size // 2 - 10
        draw.ellipse(
            [center_x - outer_radius, center_y - outer_radius,
             center_x + outer_radius, center_y + outer_radius],
            outline=primary,
            width=6
        )

        # Inner voice pattern
        inner_radius = size // 4
        segments = 12

        for i in range(segments):
            angle = (i / segments) * 2 * math.pi
            # Vary the height for audio visualization effect
            height = inner_radius * (0.3 + 0.7 * abs(math.sin(angle * 3)))

            start_x = center_x + (inner_radius - height) * math.cos(angle)
            start_y = center_y + (inner_radius - height) * math.sin(angle)
            end_x = center_x + inner_radius * math.cos(angle)
            end_y = center_y + inner_radius * math.sin(angle)

            color = secondary if i % 2 == 0 else primary
            draw.line([start_x, start_y, end_x, end_y], fill=color, width=4)

        # Center dot
        center_radius = size // 30
        draw.ellipse(
            [center_x - center_radius, center_y - center_radius,
             center_x + center_radius, center_y + center_radius],
            fill=primary
        )

        return self._save_logo(img, "voice_circle", theme)

    def create_minimalist_logo(self, size: int = 256, theme: str = "light") -> str:
        """Create minimalist W with audio bars."""
        if not PIL_AVAILABLE:
            return self._create_text_logo("W", size)

        primary = self.primary_color
        secondary = self.secondary_color

        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # W letter construction
        w_width = size // 2
        w_height = size // 3
        w_x = (size - w_width) // 2
        w_y = (size - w_height) // 2

        thickness = size // 20

        # W shape points
        points = [
            (w_x, w_y),  # Top left
            (w_x + thickness, w_y + w_height),  # Bottom left
            (w_x + w_width // 4, w_y + w_height // 2),  # First valley
            (w_x + w_width // 2, w_y + w_height),  # Center peak bottom
            (w_x + 3 * w_width // 4, w_y + w_height // 2),  # Second valley
            (w_x + w_width - thickness, w_y + w_height),  # Bottom right
            (w_x + w_width, w_y),  # Top right
            (w_x + 3 * w_width // 4, w_y),  # Top right inner
            (w_x + w_width // 2, w_y + w_height // 3),  # Center peak top
            (w_x + w_width // 4, w_y),  # Top left inner
        ]

        draw.polygon(points, fill=primary)

        # Audio bars on sides
        bar_count = 3
        bar_width = thickness // 2

        for i in range(bar_count):
            # Left bars
            bar_height = (i + 1) * w_height // (bar_count + 1)
            left_x = w_x - thickness - bar_width
            left_y = w_y + (w_height - bar_height) // 2

            draw.rectangle(
                [left_x, left_y, left_x + bar_width, left_y + bar_height],
                fill=secondary
            )

            # Right bars
            right_x = w_x + w_width + thickness
            draw.rectangle(
                [right_x, left_y, right_x + bar_width, left_y + bar_height],
                fill=secondary
            )

        return self._save_logo(img, "minimalist", theme)

    def _create_text_logo(self, char: str, size: int) -> str:
        """Create simple text-based logo as fallback."""
        # This is a fallback when PIL is not available
        return f"Text logo: {char} (PIL not available for graphics)"

    def _save_logo(self, img: Image.Image, concept: str, theme: str) -> str:
        """Save logo image and return path."""
        if not PIL_AVAILABLE:
            return "PIL not available"

        assets_dir = Path(__file__).parent
        assets_dir.mkdir(exist_ok=True)

        filename = f"whispa_logo_{concept}_{theme}.png"
        filepath = assets_dir / filename

        img.save(str(filepath), "PNG")
        return str(filepath)

    def generate_all_concepts(self, size: int = 256) -> dict:
        """Generate all logo concepts in both themes."""
        results = {}

        concepts = [
            ("wave_mic", self.create_wave_mic_logo),
            ("speech_bubble", self.create_speech_bubble_logo),
            ("audio_spiral", self.create_audio_spiral_logo),
            ("voice_circle", self.create_voice_circle_logo),
            ("minimalist", self.create_minimalist_logo)
        ]

        for concept_name, generator_func in concepts:
            results[concept_name] = {
                "light": generator_func(size, "light"),
                "dark": generator_func(size, "dark"),
                "description": self.concepts[concept_name]
            }

        return results

    def create_favicon(self, concept: str = "minimalist", size: int = 32) -> str:
        """Create favicon from chosen concept."""
        if concept == "wave_mic":
            return self.create_wave_mic_logo(size, "light")
        elif concept == "speech_bubble":
            return self.create_speech_bubble_logo(size, "light")
        elif concept == "audio_spiral":
            return self.create_audio_spiral_logo(size, "light")
        elif concept == "voice_circle":
            return self.create_voice_circle_logo(size, "light")
        else:
            return self.create_minimalist_logo(size, "light")


class LogoPreviewGUI:
    """GUI for previewing logo concepts."""

    def __init__(self):
        """Initialize logo preview GUI."""
        self.generator = WhispaLogoGenerator()
        self.root = None
        self.current_logos = {}

    def create_preview_window(self):
        """Create logo preview window."""
        self.root = tk.Tk()
        self.root.title("Whispa App - Logo Concepts")
        self.root.geometry("900x700")

        # Title
        title_label = tk.Label(
            self.root,
            text="Whispa App Logo Concepts",
            font=("Arial", 18, "bold")
        )
        title_label.pack(pady=10)

        # Instructions
        info_label = tk.Label(
            self.root,
            text="Choose your preferred logo concept for the application",
            font=("Arial", 12)
        )
        info_label.pack(pady=5)

        # Logo concepts frame
        concepts_frame = tk.Frame(self.root)
        concepts_frame.pack(fill="both", expand=True, padx=20, pady=10)

        # Generate and display concepts
        self._generate_concept_previews(concepts_frame)

        # Action buttons
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=10)

        generate_btn = tk.Button(
            button_frame,
            text="Generate All Concepts",
            command=self._generate_all,
            font=("Arial", 12),
            bg="#2196F3",
            fg="white",
            padx=20
        )
        generate_btn.pack(side="left", padx=10)

        export_btn = tk.Button(
            button_frame,
            text="Export Selected",
            command=self._export_selected,
            font=("Arial", 12),
            bg="#FF6B35",
            fg="white",
            padx=20
        )
        export_btn.pack(side="left", padx=10)

        # Status
        self.status_label = tk.Label(
            self.root,
            text="Ready to generate logo concepts",
            font=("Arial", 10),
            fg="gray"
        )
        self.status_label.pack(pady=5)

    def _generate_concept_previews(self, parent):
        """Generate concept previews."""
        concepts = [
            ("Wave + Microphone", "🎙️", "Modern microphone with sound waves"),
            ("Speech Bubble", "💬", "Clean speech bubble with audio lines"),
            ("Audio Spiral", "🌀", "Spiral pattern representing audio flow"),
            ("Voice Circle", "⭕", "Circular design with voice visualization"),
            ("Minimalist W", "W", "Simple W letter with audio bars")
        ]

        row = 0
        col = 0
        max_cols = 3

        for name, icon, description in concepts:
            # Concept frame
            concept_frame = tk.LabelFrame(parent, text=name, font=("Arial", 12, "bold"))
            concept_frame.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")

            # Icon (placeholder)
            icon_label = tk.Label(
                concept_frame,
                text=icon,
                font=("Arial", 48)
            )
            icon_label.pack(pady=10)

            # Description
            desc_label = tk.Label(
                concept_frame,
                text=description,
                font=("Arial", 10),
                wraplength=150,
                justify="center"
            )
            desc_label.pack(pady=5)

            # Theme buttons
            theme_frame = tk.Frame(concept_frame)
            theme_frame.pack(pady=5)

            light_btn = tk.Button(
                theme_frame,
                text="Light",
                command=lambda n=name: self._preview_concept(n, "light")
            )
            light_btn.pack(side="left", padx=2)

            dark_btn = tk.Button(
                theme_frame,
                text="Dark",
                command=lambda n=name: self._preview_concept(n, "dark")
            )
            dark_btn.pack(side="left", padx=2)

            col += 1
            if col >= max_cols:
                col = 0
                row += 1

        # Configure grid weights
        for i in range(max_cols):
            parent.grid_columnconfigure(i, weight=1)

    def _preview_concept(self, concept: str, theme: str):
        """Preview a specific concept."""
        self.status_label.config(text=f"Generating {concept} ({theme} theme)...")
        self.root.update()

        try:
            # Map concept names to generator methods
            concept_map = {
                "Wave + Microphone": "wave_mic",
                "Speech Bubble": "speech_bubble",
                "Audio Spiral": "audio_spiral",
                "Voice Circle": "voice_circle",
                "Minimalist W": "minimalist"
            }

            concept_key = concept_map.get(concept, "minimalist")

            if concept_key == "wave_mic":
                result = self.generator.create_wave_mic_logo(256, theme)
            elif concept_key == "speech_bubble":
                result = self.generator.create_speech_bubble_logo(256, theme)
            elif concept_key == "audio_spiral":
                result = self.generator.create_audio_spiral_logo(256, theme)
            elif concept_key == "voice_circle":
                result = self.generator.create_voice_circle_logo(256, theme)
            else:
                result = self.generator.create_minimalist_logo(256, theme)

            self.status_label.config(text=f"Generated: {result}")

        except Exception as e:
            self.status_label.config(text=f"Error: {e}")

    def _generate_all(self):
        """Generate all logo concepts."""
        self.status_label.config(text="Generating all logo concepts...")
        self.root.update()

        try:
            results = self.generator.generate_all_concepts(256)
            self.current_logos = results

            count = sum(len(themes) for themes in results.values())
            self.status_label.config(text=f"Generated {count} logo variations successfully!")

        except Exception as e:
            self.status_label.config(text=f"Error generating logos: {e}")

    def _export_selected(self):
        """Export selected logo concepts."""
        if not self.current_logos:
            self.status_label.config(text="Please generate concepts first")
            return

        self.status_label.config(text="Logos saved to assets folder")

    def show(self):
        """Show the preview GUI."""
        self.create_preview_window()
        self.root.mainloop()


def create_logo_concepts():
    """Create and preview logo concepts."""
    preview = LogoPreviewGUI()
    preview.show()


if __name__ == "__main__":
    create_logo_concepts()