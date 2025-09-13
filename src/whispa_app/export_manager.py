"""
Export Manager for Phase 5: Advanced Export Capabilities

This module provides comprehensive export functionality for transcriptions and translations
in multiple formats including SRT, VTT, DOCX, PDF, JSON, and CSV.
"""

import os
import json
import csv
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
import re


@dataclass
class TranscriptSegment:
    """Represents a segment of transcription with timestamp and speaker info."""
    start_time: float
    end_time: float
    text: str
    speaker: Optional[str] = None
    confidence: float = 1.0
    language: str = "en"


@dataclass
class ExportSession:
    """Represents a complete export session with metadata."""
    title: str
    source_file: str
    transcription: str
    translation: Optional[str] = None
    source_language: str = "en"
    target_language: Optional[str] = None
    segments: List[TranscriptSegment] = None
    created_at: datetime = None
    processing_time: float = 0.0
    device_used: str = "cpu"
    model_info: Dict[str, str] = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.segments is None:
            self.segments = []
        if self.model_info is None:
            self.model_info = {}


class ExportManager:
    """Manages export operations for transcriptions and translations."""

    def __init__(self):
        """Initialize the export manager."""
        self.supported_formats = {
            'txt': self._export_txt,
            'json': self._export_json,
            'csv': self._export_csv,
            'srt': self._export_srt,
            'vtt': self._export_vtt,
            'docx': self._export_docx,
            'pdf': self._export_pdf,
            'html': self._export_html
        }

        logging.info(f"Export manager initialized with {len(self.supported_formats)} formats")

    def export_session(self, session: ExportSession, output_path: str,
                      export_format: str, **options) -> bool:
        """
        Export a session to specified format.

        Args:
            session: ExportSession to export
            output_path: Output file path
            export_format: Target format (txt, json, csv, srt, vtt, docx, pdf, html)
            **options: Format-specific options

        Returns:
            True if export successful, False otherwise
        """
        if export_format not in self.supported_formats:
            logging.error(f"Unsupported export format: {export_format}")
            return False

        try:
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            # Call appropriate export function
            export_func = self.supported_formats[export_format]
            export_func(session, output_path, **options)

            logging.info(f"Successfully exported to {output_path}")
            return True

        except Exception as e:
            logging.error(f"Export failed: {e}")
            return False

    def _export_txt(self, session: ExportSession, output_path: str,
                   include_timestamps: bool = False, include_speakers: bool = False,
                   include_metadata: bool = True, **kwargs) -> None:
        """Export as plain text file."""
        with open(output_path, 'w', encoding='utf-8') as f:
            # Write metadata header if requested
            if include_metadata:
                f.write(f"# {session.title}\n")
                f.write(f"# Source: {os.path.basename(session.source_file)}\n")
                f.write(f"# Created: {session.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"# Language: {session.source_language}")
                if session.target_language:
                    f.write(f" → {session.target_language}")
                f.write("\n\n")

            # Write transcription
            f.write("## TRANSCRIPTION\n\n")

            if session.segments and (include_timestamps or include_speakers):
                # Formatted output with segments
                for segment in session.segments:
                    line_parts = []

                    if include_timestamps:
                        start_time = self._format_timestamp(segment.start_time)
                        end_time = self._format_timestamp(segment.end_time)
                        line_parts.append(f"[{start_time} - {end_time}]")

                    if include_speakers and segment.speaker:
                        line_parts.append(f"{segment.speaker}:")

                    line_parts.append(segment.text)
                    f.write(" ".join(line_parts) + "\n\n")
            else:
                # Plain text output
                f.write(session.transcription + "\n\n")

            # Write translation if available
            if session.translation:
                f.write(f"## TRANSLATION ({session.target_language.upper()})\n\n")
                f.write(session.translation + "\n")

    def _export_json(self, session: ExportSession, output_path: str,
                    pretty: bool = True, include_segments: bool = True, **kwargs) -> None:
        """Export as JSON file."""
        # Convert session to dictionary
        data = {
            'metadata': {
                'title': session.title,
                'source_file': session.source_file,
                'created_at': session.created_at.isoformat(),
                'processing_time': session.processing_time,
                'device_used': session.device_used,
                'model_info': session.model_info,
                'source_language': session.source_language,
                'target_language': session.target_language,
                'export_timestamp': datetime.now().isoformat()
            },
            'transcription': {
                'text': session.transcription,
                'language': session.source_language
            }
        }

        if session.translation:
            data['translation'] = {
                'text': session.translation,
                'language': session.target_language
            }

        if include_segments and session.segments:
            data['segments'] = [
                {
                    'start_time': seg.start_time,
                    'end_time': seg.end_time,
                    'text': seg.text,
                    'speaker': seg.speaker,
                    'confidence': seg.confidence,
                    'language': seg.language
                }
                for seg in session.segments
            ]

        # Write JSON
        with open(output_path, 'w', encoding='utf-8') as f:
            if pretty:
                json.dump(data, f, indent=2, ensure_ascii=False)
            else:
                json.dump(data, f, ensure_ascii=False)

    def _export_csv(self, session: ExportSession, output_path: str,
                   include_translation: bool = True, **kwargs) -> None:
        """Export as CSV file."""
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            if session.segments:
                # Segment-based CSV
                fieldnames = ['start_time', 'end_time', 'speaker', 'transcription', 'confidence']
                if include_translation and session.translation:
                    fieldnames.append('translation')

                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()

                # Split translation by segments if available
                translation_segments = []
                if include_translation and session.translation:
                    # Simple approach: split translation by sentences/segments
                    sentences = re.split(r'[.!?]+', session.translation)
                    translation_segments = [s.strip() for s in sentences if s.strip()]

                for i, segment in enumerate(session.segments):
                    row = {
                        'start_time': segment.start_time,
                        'end_time': segment.end_time,
                        'speaker': segment.speaker or '',
                        'transcription': segment.text,
                        'confidence': segment.confidence
                    }

                    if include_translation and translation_segments:
                        # Match translation segment if available
                        if i < len(translation_segments):
                            row['translation'] = translation_segments[i]
                        else:
                            row['translation'] = ''

                    writer.writerow(row)
            else:
                # Simple CSV with full text
                fieldnames = ['type', 'language', 'text', 'timestamp']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()

                writer.writerow({
                    'type': 'transcription',
                    'language': session.source_language,
                    'text': session.transcription,
                    'timestamp': session.created_at.isoformat()
                })

                if include_translation and session.translation:
                    writer.writerow({
                        'type': 'translation',
                        'language': session.target_language,
                        'text': session.translation,
                        'timestamp': session.created_at.isoformat()
                    })

    def _export_srt(self, session: ExportSession, output_path: str,
                   max_chars_per_line: int = 42, max_duration: float = 6.0, **kwargs) -> None:
        """Export as SRT subtitle file."""
        if not session.segments:
            # Create pseudo-segments from full text
            session.segments = self._create_pseudo_segments(session.transcription)

        with open(output_path, 'w', encoding='utf-8') as f:
            subtitle_num = 1

            for segment in session.segments:
                # Format timestamps for SRT
                start_srt = self._format_srt_timestamp(segment.start_time)
                end_srt = self._format_srt_timestamp(segment.end_time)

                # Split long text into multiple lines
                text_lines = self._split_subtitle_text(segment.text, max_chars_per_line)

                # Write SRT entry
                f.write(f"{subtitle_num}\n")
                f.write(f"{start_srt} --> {end_srt}\n")
                f.write("\n".join(text_lines) + "\n\n")

                subtitle_num += 1

    def _export_vtt(self, session: ExportSession, output_path: str,
                   include_speakers: bool = True, **kwargs) -> None:
        """Export as VTT (WebVTT) subtitle file."""
        if not session.segments:
            session.segments = self._create_pseudo_segments(session.transcription)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("WEBVTT\n\n")

            for i, segment in enumerate(session.segments):
                # Format timestamps for VTT
                start_vtt = self._format_vtt_timestamp(segment.start_time)
                end_vtt = self._format_vtt_timestamp(segment.end_time)

                # Include speaker information if available
                text = segment.text
                if include_speakers and segment.speaker:
                    text = f"<v {segment.speaker}>{text}"

                # Write VTT entry
                f.write(f"{start_vtt} --> {end_vtt}\n")
                f.write(f"{text}\n\n")

    def _export_docx(self, session: ExportSession, output_path: str,
                    include_metadata: bool = True, **kwargs) -> None:
        """Export as DOCX Word document."""
        try:
            from docx import Document
            from docx.shared import Inches, RGBColor
            from docx.enum.style import WD_STYLE_TYPE
        except ImportError:
            logging.warning("python-docx not available, falling back to TXT export")
            self._export_txt(session, output_path.replace('.docx', '.txt'), **kwargs)
            return

        doc = Document()

        # Title
        title = doc.add_heading(session.title, 0)
        title.alignment = 1  # Center alignment

        if include_metadata:
            # Metadata table
            metadata_table = doc.add_table(rows=0, cols=2)
            metadata_table.style = 'Light Grid Accent 1'

            metadata_items = [
                ('Source File', os.path.basename(session.source_file)),
                ('Created', session.created_at.strftime('%Y-%m-%d %H:%M:%S')),
                ('Language', session.source_language),
                ('Processing Time', f"{session.processing_time:.2f}s"),
                ('Device Used', session.device_used)
            ]

            if session.target_language:
                metadata_items.append(('Target Language', session.target_language))

            for key, value in metadata_items:
                row_cells = metadata_table.add_row().cells
                row_cells[0].text = key
                row_cells[1].text = value

            doc.add_paragraph()  # Space

        # Transcription section
        doc.add_heading('Transcription', level=1)

        if session.segments:
            # Formatted with timestamps/speakers
            for segment in session.segments:
                p = doc.add_paragraph()

                if segment.speaker:
                    run = p.add_run(f"{segment.speaker}: ")
                    run.bold = True
                    run.font.color.rgb = RGBColor(0, 0, 139)  # Dark blue

                timestamp = self._format_timestamp(segment.start_time)
                run = p.add_run(f"[{timestamp}] ")
                run.font.color.rgb = RGBColor(128, 128, 128)  # Gray

                p.add_run(segment.text)
        else:
            # Plain text
            doc.add_paragraph(session.transcription)

        # Translation section
        if session.translation:
            doc.add_heading(f'Translation ({session.target_language.upper()})', level=1)
            doc.add_paragraph(session.translation)

        doc.save(output_path)

    def _export_pdf(self, session: ExportSession, output_path: str, **kwargs) -> None:
        """Export as PDF document."""
        try:
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib import colors
            from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
        except ImportError:
            logging.warning("reportlab not available, falling back to TXT export")
            self._export_txt(session, output_path.replace('.pdf', '.txt'), **kwargs)
            return

        doc = SimpleDocTemplate(output_path, pagesize=A4,
                              rightMargin=72, leftMargin=72,
                              topMargin=72, bottomMargin=18)

        story = []
        styles = getSampleStyleSheet()

        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=30,
            alignment=TA_CENTER
        )
        story.append(Paragraph(session.title, title_style))
        story.append(Spacer(1, 12))

        # Metadata table
        metadata_data = [
            ['Source File', os.path.basename(session.source_file)],
            ['Created', session.created_at.strftime('%Y-%m-%d %H:%M:%S')],
            ['Language', session.source_language],
            ['Processing Time', f"{session.processing_time:.2f}s"]
        ]

        if session.target_language:
            metadata_data.append(['Target Language', session.target_language])

        metadata_table = Table(metadata_data)
        metadata_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('BACKGROUND', (1, 0), (1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))

        story.append(metadata_table)
        story.append(Spacer(1, 20))

        # Transcription
        story.append(Paragraph("Transcription", styles['Heading2']))
        story.append(Spacer(1, 12))

        transcription_style = ParagraphStyle(
            'TranscriptionStyle',
            parent=styles['Normal'],
            alignment=TA_JUSTIFY,
            spaceAfter=12
        )

        if session.segments:
            for segment in session.segments:
                if segment.speaker:
                    text = f"<b>{segment.speaker}:</b> {segment.text}"
                else:
                    text = segment.text

                timestamp = self._format_timestamp(segment.start_time)
                text_with_timestamp = f"<font color='gray'>[{timestamp}]</font> {text}"

                story.append(Paragraph(text_with_timestamp, transcription_style))
        else:
            story.append(Paragraph(session.transcription, transcription_style))

        # Translation
        if session.translation:
            story.append(Spacer(1, 20))
            story.append(Paragraph(f"Translation ({session.target_language.upper()})", styles['Heading2']))
            story.append(Spacer(1, 12))
            story.append(Paragraph(session.translation, transcription_style))

        doc.build(story)

    def _export_html(self, session: ExportSession, output_path: str,
                    include_css: bool = True, **kwargs) -> None:
        """Export as HTML document."""
        html_content = self._generate_html(session, include_css)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

    def _generate_html(self, session: ExportSession, include_css: bool = True) -> str:
        """Generate HTML content for the session."""
        css = """
        <style>
            body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
            .header { text-align: center; border-bottom: 2px solid #333; padding-bottom: 20px; margin-bottom: 30px; }
            .metadata { background: #f5f5f5; padding: 15px; border-radius: 5px; margin-bottom: 20px; }
            .metadata table { width: 100%; border-collapse: collapse; }
            .metadata th, .metadata td { text-align: left; padding: 5px 10px; }
            .metadata th { background: #ddd; font-weight: bold; }
            .section { margin-bottom: 30px; }
            .segment { margin-bottom: 15px; padding: 10px; border-left: 3px solid #007acc; }
            .timestamp { color: #666; font-size: 0.9em; }
            .speaker { color: #007acc; font-weight: bold; }
            .translation { background: #f9f9f9; padding: 15px; border-radius: 5px; }
        </style>
        """ if include_css else ""

        # Build HTML
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{session.title}</title>
    {css}
</head>
<body>
    <div class="header">
        <h1>{session.title}</h1>
    </div>

    <div class="metadata">
        <h2>Metadata</h2>
        <table>
            <tr><th>Source File</th><td>{os.path.basename(session.source_file)}</td></tr>
            <tr><th>Created</th><td>{session.created_at.strftime('%Y-%m-%d %H:%M:%S')}</td></tr>
            <tr><th>Language</th><td>{session.source_language}</td></tr>
            <tr><th>Processing Time</th><td>{session.processing_time:.2f}s</td></tr>
            <tr><th>Device Used</th><td>{session.device_used}</td></tr>
"""

        if session.target_language:
            html += f"            <tr><th>Target Language</th><td>{session.target_language}</td></tr>\n"

        html += """        </table>
    </div>

    <div class="section">
        <h2>Transcription</h2>
"""

        # Add transcription content
        if session.segments:
            for segment in session.segments:
                timestamp = self._format_timestamp(segment.start_time)
                speaker_html = f'<span class="speaker">{segment.speaker}:</span> ' if segment.speaker else ''

                html += f"""        <div class="segment">
            <span class="timestamp">[{timestamp}]</span> {speaker_html}{segment.text}
        </div>
"""
        else:
            html += f"        <p>{session.transcription}</p>\n"

        html += "    </div>\n"

        # Add translation if available
        if session.translation:
            html += f"""    <div class="section">
        <h2>Translation ({session.target_language.upper()})</h2>
        <div class="translation">
            <p>{session.translation}</p>
        </div>
    </div>
"""

        html += """</body>
</html>"""

        return html

    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds to MM:SS format."""
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes:02d}:{secs:02d}"

    def _format_srt_timestamp(self, seconds: float) -> str:
        """Format seconds to SRT timestamp format (HH:MM:SS,mmm)."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        milliseconds = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"

    def _format_vtt_timestamp(self, seconds: float) -> str:
        """Format seconds to VTT timestamp format (HH:MM:SS.mmm)."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        milliseconds = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{milliseconds:03d}"

    def _split_subtitle_text(self, text: str, max_chars: int) -> List[str]:
        """Split text into subtitle-appropriate lines."""
        words = text.split()
        lines = []
        current_line = []
        current_length = 0

        for word in words:
            if current_length + len(word) + 1 <= max_chars:
                current_line.append(word)
                current_length += len(word) + 1
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
                current_length = len(word)

        if current_line:
            lines.append(' '.join(current_line))

        return lines

    def _create_pseudo_segments(self, text: str, segment_duration: float = 5.0) -> List[TranscriptSegment]:
        """Create pseudo-segments from plain text for subtitle generation."""
        sentences = re.split(r'[.!?]+', text)
        segments = []
        current_time = 0.0

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            # Estimate duration based on word count (approximate)
            word_count = len(sentence.split())
            estimated_duration = max(segment_duration, word_count * 0.5)

            segments.append(TranscriptSegment(
                start_time=current_time,
                end_time=current_time + estimated_duration,
                text=sentence,
                confidence=1.0
            ))

            current_time += estimated_duration + 0.5  # Small gap between segments

        return segments

    def get_supported_formats(self) -> List[str]:
        """Get list of supported export formats."""
        return list(self.supported_formats.keys())

    def batch_export(self, session: ExportSession, output_dir: str,
                    formats: List[str], base_filename: Optional[str] = None) -> Dict[str, bool]:
        """
        Export session to multiple formats.

        Args:
            session: ExportSession to export
            output_dir: Output directory
            formats: List of formats to export to
            base_filename: Base filename (without extension)

        Returns:
            Dictionary mapping format to success status
        """
        if base_filename is None:
            base_filename = session.title.replace(' ', '_').replace('/', '_')

        results = {}

        for fmt in formats:
            if fmt not in self.supported_formats:
                results[fmt] = False
                continue

            output_path = os.path.join(output_dir, f"{base_filename}.{fmt}")
            results[fmt] = self.export_session(session, output_path, fmt)

        return results


# Global export manager instance
_export_manager = None


def get_export_manager() -> ExportManager:
    """Get global export manager instance."""
    global _export_manager
    if _export_manager is None:
        _export_manager = ExportManager()
    return _export_manager