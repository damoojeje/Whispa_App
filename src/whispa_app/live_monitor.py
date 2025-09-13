"""
Live Monitoring and Visualization System for Phase 6: Real-time Features

This module provides real-time monitoring, visualization, and dashboard capabilities
for live audio processing, transcription, and translation streams.
"""

import logging
import threading
import time
import json
from typing import Dict, List, Any, Optional, Callable, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import deque
import math

# Visualization imports with fallbacks
try:
    import matplotlib.pyplot as plt
    import matplotlib.animation as animation
    from matplotlib.figure import Figure
    import numpy as np
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    logging.warning("Matplotlib not available - visualization features disabled")

try:
    import tkinter as tk
    from tkinter import ttk
    import customtkinter as ctk
    GUI_AVAILABLE = True
except ImportError:
    GUI_AVAILABLE = False
    logging.warning("GUI libraries not available - live monitor GUI disabled")

from .realtime_processor import StreamingSegment, StreamingStats, StreamingStatus


@dataclass
class MonitoringMetrics:
    """Metrics for live monitoring."""
    timestamp: float
    latency: float
    confidence: float
    audio_level: float
    processing_load: float
    memory_usage: float
    segment_rate: float  # Segments per second
    error_rate: float


@dataclass
class VisualizationConfig:
    """Configuration for live visualization."""
    # Display settings
    update_interval: float = 0.1  # Seconds between updates
    history_duration: float = 60.0  # Seconds of history to keep
    max_data_points: int = 600  # Maximum points on graphs

    # Audio visualization
    show_waveform: bool = True
    show_spectrum: bool = True
    waveform_color: str = "#00ff00"
    spectrum_color: str = "#0080ff"

    # Metrics visualization
    show_latency_graph: bool = True
    show_confidence_graph: bool = True
    show_performance_graph: bool = True

    # Thresholds for alerts
    max_latency_warning: float = 2.0
    min_confidence_warning: float = 0.6
    max_cpu_warning: float = 80.0


class LiveMonitor:
    """Monitors and visualizes real-time processing."""

    def __init__(self, config: Optional[VisualizationConfig] = None):
        """
        Initialize live monitor.

        Args:
            config: Visualization configuration
        """
        self.config = config or VisualizationConfig()

        # Data storage
        self.metrics_history = deque(maxlen=self.config.max_data_points)
        self.audio_buffer = deque(maxlen=1024)  # Recent audio samples
        self.segment_history = deque(maxlen=100)  # Recent segments

        # State
        self.is_monitoring = False
        self.monitoring_thread = None

        # Callbacks
        self.alert_callbacks: List[Callable[[str, str, float], None]] = []

        # Statistics
        self.start_time = None
        self.last_update = 0.0

        # GUI components
        self.root = None
        self.dashboard = None

        logging.info("Live monitor initialized")

    def start_monitoring(self, realtime_processor) -> bool:
        """
        Start live monitoring.

        Args:
            realtime_processor: RealTimeProcessor instance to monitor

        Returns:
            True if started successfully, False otherwise
        """
        if self.is_monitoring:
            logging.warning("Monitoring already active")
            return True

        try:
            self.realtime_processor = realtime_processor
            self.start_time = time.time()
            self.is_monitoring = True

            # Add callbacks to real-time processor
            realtime_processor.add_segment_callback(self._on_new_segment)
            realtime_processor.add_status_callback(self._on_status_change)

            # Start monitoring thread
            self.monitoring_thread = threading.Thread(
                target=self._monitoring_loop, daemon=True
            )
            self.monitoring_thread.start()

            logging.info("Live monitoring started")
            return True

        except Exception as e:
            logging.error(f"Failed to start monitoring: {e}")
            self.is_monitoring = False
            return False

    def stop_monitoring(self) -> None:
        """Stop live monitoring."""
        self.is_monitoring = False

        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=2.0)

        logging.info("Live monitoring stopped")

    def _monitoring_loop(self) -> None:
        """Main monitoring loop."""
        while self.is_monitoring:
            try:
                current_time = time.time()

                # Collect metrics
                metrics = self._collect_metrics()
                if metrics:
                    self.metrics_history.append(metrics)

                    # Check for alerts
                    self._check_alerts(metrics)

                # Update GUI if available
                if self.dashboard:
                    self.dashboard.update_displays()

                self.last_update = current_time

                # Sleep until next update
                time.sleep(self.config.update_interval)

            except Exception as e:
                logging.error(f"Monitoring loop error: {e}")
                time.sleep(1.0)

    def _collect_metrics(self) -> Optional[MonitoringMetrics]:
        """Collect current monitoring metrics."""
        try:
            current_time = time.time()

            # Get statistics from real-time processor
            stats = self.realtime_processor.get_statistics()

            # Calculate segment rate
            recent_segments = [s for s in self.segment_history
                             if current_time - s.timestamp < 10.0]
            segment_rate = len(recent_segments) / 10.0 if recent_segments else 0.0

            # Calculate error rate
            error_rate = (stats.processing_errors / max(stats.total_segments, 1)) * 100

            # Get system metrics (simplified)
            processing_load = min(stats.average_latency * 50, 100.0)  # Rough estimate
            memory_usage = 50.0  # Placeholder - would use psutil in real implementation

            # Audio level (from most recent audio data)
            audio_level = 0.0
            if self.audio_buffer:
                recent_audio = list(self.audio_buffer)[-100:]  # Last 100 samples
                if recent_audio:
                    audio_level = np.sqrt(np.mean(np.array(recent_audio) ** 2)) if MATPLOTLIB_AVAILABLE else 0.0

            return MonitoringMetrics(
                timestamp=current_time,
                latency=stats.average_latency,
                confidence=stats.average_confidence,
                audio_level=audio_level,
                processing_load=processing_load,
                memory_usage=memory_usage,
                segment_rate=segment_rate,
                error_rate=error_rate
            )

        except Exception as e:
            logging.error(f"Error collecting metrics: {e}")
            return None

    def _check_alerts(self, metrics: MonitoringMetrics) -> None:
        """Check metrics against thresholds and trigger alerts."""
        alerts = []

        # Latency alerts
        if metrics.latency > self.config.max_latency_warning:
            alerts.append(("WARNING", "High Latency", metrics.latency))

        # Confidence alerts
        if metrics.confidence < self.config.min_confidence_warning:
            alerts.append(("WARNING", "Low Confidence", metrics.confidence))

        # CPU alerts
        if metrics.processing_load > self.config.max_cpu_warning:
            alerts.append(("WARNING", "High CPU Usage", metrics.processing_load))

        # Trigger alert callbacks
        for alert_type, message, value in alerts:
            for callback in self.alert_callbacks:
                try:
                    callback(alert_type, message, value)
                except Exception as e:
                    logging.error(f"Error in alert callback: {e}")

    def _on_new_segment(self, segment: StreamingSegment) -> None:
        """Handle new segment from real-time processor."""
        self.segment_history.append(segment)

        # Store audio data for visualization
        if len(segment.audio_data) > 0:
            # Downsample for visualization if needed
            step = max(1, len(segment.audio_data) // 100)
            samples = segment.audio_data[::step]
            self.audio_buffer.extend(samples)

    def _on_status_change(self, status: StreamingStatus, message: str) -> None:
        """Handle status change from real-time processor."""
        logging.info(f"Status change: {status.value} - {message}")

        # Update GUI status if available
        if self.dashboard:
            self.dashboard.update_status(status, message)

    def create_dashboard(self) -> bool:
        """
        Create live monitoring dashboard GUI.

        Returns:
            True if created successfully, False otherwise
        """
        if not GUI_AVAILABLE:
            logging.error("GUI libraries not available - cannot create dashboard")
            return False

        try:
            self.root = ctk.CTk()
            self.root.title("Whispa Live Monitor")
            self.root.geometry("1200x800")

            self.dashboard = LiveDashboard(self.root, self)
            self.dashboard.create_layout()

            logging.info("Live monitoring dashboard created")
            return True

        except Exception as e:
            logging.error(f"Failed to create dashboard: {e}")
            return False

    def show_dashboard(self) -> None:
        """Show the live monitoring dashboard."""
        if self.root:
            self.root.mainloop()
        else:
            logging.error("Dashboard not created")

    def get_metrics_history(self, duration: float = None) -> List[MonitoringMetrics]:
        """
        Get metrics history.

        Args:
            duration: Duration in seconds (None for all)

        Returns:
            List of metrics within the duration
        """
        if duration is None:
            return list(self.metrics_history)

        current_time = time.time()
        return [m for m in self.metrics_history
                if current_time - m.timestamp <= duration]

    def export_metrics(self, filepath: str) -> bool:
        """
        Export metrics to JSON file.

        Args:
            filepath: Output file path

        Returns:
            True if successful, False otherwise
        """
        try:
            metrics_data = []
            for metric in self.metrics_history:
                metrics_data.append({
                    'timestamp': metric.timestamp,
                    'latency': metric.latency,
                    'confidence': metric.confidence,
                    'audio_level': metric.audio_level,
                    'processing_load': metric.processing_load,
                    'memory_usage': metric.memory_usage,
                    'segment_rate': metric.segment_rate,
                    'error_rate': metric.error_rate
                })

            export_data = {
                'session_start': self.start_time,
                'export_time': time.time(),
                'total_metrics': len(metrics_data),
                'metrics': metrics_data
            }

            with open(filepath, 'w') as f:
                json.dump(export_data, f, indent=2)

            logging.info(f"Metrics exported to {filepath}")
            return True

        except Exception as e:
            logging.error(f"Failed to export metrics: {e}")
            return False

    def add_alert_callback(self, callback: Callable[[str, str, float], None]) -> None:
        """Add alert callback function."""
        self.alert_callbacks.append(callback)


class LiveDashboard:
    """GUI dashboard for live monitoring."""

    def __init__(self, root: tk.Tk, monitor: LiveMonitor):
        """
        Initialize dashboard.

        Args:
            root: Tkinter root window
            monitor: LiveMonitor instance
        """
        self.root = root
        self.monitor = monitor

        # GUI components
        self.status_label = None
        self.metrics_frame = None
        self.plot_frame = None

        # Status variables
        self.current_status = StreamingStatus.STOPPED
        self.current_message = "Ready"

    def create_layout(self) -> None:
        """Create dashboard layout."""
        # Main container
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        main_frame = ctk.CTkFrame(self.root)
        main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        main_frame.grid_rowconfigure(1, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        # Title
        title_label = ctk.CTkLabel(
            main_frame,
            text="🎙️ Whispa Live Monitor",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.grid(row=0, column=0, pady=10)

        # Status section
        self._create_status_section(main_frame)

        # Metrics section
        self._create_metrics_section(main_frame)

        # Controls section
        self._create_controls_section(main_frame)

    def _create_status_section(self, parent) -> None:
        """Create status display section."""
        status_frame = ctk.CTkFrame(parent)
        status_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        status_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(status_frame, text="Status:").grid(row=0, column=0, padx=10, pady=5)

        self.status_label = ctk.CTkLabel(
            status_frame,
            text="STOPPED - Ready",
            font=ctk.CTkFont(weight="bold")
        )
        self.status_label.grid(row=0, column=1, sticky="w", pady=5)

    def _create_metrics_section(self, parent) -> None:
        """Create metrics display section."""
        self.metrics_frame = ctk.CTkScrollableFrame(parent, height=400)
        self.metrics_frame.grid(row=2, column=0, sticky="nsew", padx=10, pady=5)

        # Metrics labels
        self.metrics_labels = {}

        metrics = [
            ("Latency", "0.00s"),
            ("Confidence", "0%"),
            ("Audio Level", "0.00"),
            ("Processing Load", "0%"),
            ("Memory Usage", "0%"),
            ("Segment Rate", "0.0/s"),
            ("Error Rate", "0%"),
            ("Session Duration", "00:00:00")
        ]

        for i, (name, initial_value) in enumerate(metrics):
            # Metric name
            name_label = ctk.CTkLabel(
                self.metrics_frame,
                text=f"{name}:",
                font=ctk.CTkFont(weight="bold")
            )
            name_label.grid(row=i, column=0, sticky="w", padx=10, pady=2)

            # Metric value
            value_label = ctk.CTkLabel(
                self.metrics_frame,
                text=initial_value,
                font=ctk.CTkFont(family="monospace")
            )
            value_label.grid(row=i, column=1, sticky="w", padx=20, pady=2)

            self.metrics_labels[name.lower().replace(" ", "_")] = value_label

    def _create_controls_section(self, parent) -> None:
        """Create controls section."""
        controls_frame = ctk.CTkFrame(parent)
        controls_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=5)

        # Export button
        export_btn = ctk.CTkButton(
            controls_frame,
            text="📊 Export Metrics",
            command=self._export_metrics
        )
        export_btn.pack(side="left", padx=10, pady=10)

        # Clear history button
        clear_btn = ctk.CTkButton(
            controls_frame,
            text="🗑️ Clear History",
            command=self._clear_history
        )
        clear_btn.pack(side="left", padx=10, pady=10)

    def update_displays(self) -> None:
        """Update all displays with current data."""
        try:
            # Update metrics
            self._update_metrics()

            # Update plots (if matplotlib available)
            if MATPLOTLIB_AVAILABLE:
                self._update_plots()

        except Exception as e:
            logging.error(f"Error updating displays: {e}")

    def _update_metrics(self) -> None:
        """Update metrics display."""
        if not self.metrics_labels:
            return

        # Get latest metrics
        recent_metrics = self.monitor.get_metrics_history(1.0)
        if not recent_metrics:
            return

        latest = recent_metrics[-1]

        # Update labels
        updates = {
            "latency": f"{latest.latency:.3f}s",
            "confidence": f"{latest.confidence:.1%}",
            "audio_level": f"{latest.audio_level:.3f}",
            "processing_load": f"{latest.processing_load:.1f}%",
            "memory_usage": f"{latest.memory_usage:.1f}%",
            "segment_rate": f"{latest.segment_rate:.1f}/s",
            "error_rate": f"{latest.error_rate:.1f}%"
        }

        # Session duration
        if self.monitor.start_time:
            duration = time.time() - self.monitor.start_time
            hours = int(duration // 3600)
            minutes = int((duration % 3600) // 60)
            seconds = int(duration % 60)
            updates["session_duration"] = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

        # Apply updates
        for key, value in updates.items():
            if key in self.metrics_labels:
                self.metrics_labels[key].configure(text=value)

    def _update_plots(self) -> None:
        """Update plots (placeholder - would implement with matplotlib)."""
        # This would create/update real-time plots of:
        # - Audio waveform
        # - Frequency spectrum
        # - Latency over time
        # - Confidence over time
        # - Processing load over time
        pass

    def update_status(self, status: StreamingStatus, message: str) -> None:
        """Update status display."""
        self.current_status = status
        self.current_message = message

        if self.status_label:
            status_text = f"{status.value.upper()} - {message}"
            self.status_label.configure(text=status_text)

            # Color coding
            color_map = {
                StreamingStatus.STOPPED: "gray",
                StreamingStatus.STARTING: "orange",
                StreamingStatus.STREAMING: "green",
                StreamingStatus.PAUSED: "yellow",
                StreamingStatus.ERROR: "red"
            }

            color = color_map.get(status, "gray")
            # Would apply color to status label

    def _export_metrics(self) -> None:
        """Export metrics to file."""
        try:
            from tkinter import filedialog

            filename = filedialog.asksaveasfilename(
                title="Export Metrics",
                defaultextension=".json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )

            if filename:
                success = self.monitor.export_metrics(filename)
                if success:
                    # Show success message
                    from tkinter import messagebox
                    messagebox.showinfo("Export Success", f"Metrics exported to {filename}")

        except Exception as e:
            logging.error(f"Error in export dialog: {e}")

    def _clear_history(self) -> None:
        """Clear metrics history."""
        try:
            from tkinter import messagebox

            result = messagebox.askyesno(
                "Clear History",
                "Are you sure you want to clear all metrics history?"
            )

            if result:
                self.monitor.metrics_history.clear()
                self.monitor.segment_history.clear()
                logging.info("Metrics history cleared")

        except Exception as e:
            logging.error(f"Error clearing history: {e}")


# Global live monitor instance
_live_monitor = None


def get_live_monitor(config: Optional[VisualizationConfig] = None) -> LiveMonitor:
    """Get global live monitor instance."""
    global _live_monitor
    if _live_monitor is None:
        _live_monitor = LiveMonitor(config)
    return _live_monitor