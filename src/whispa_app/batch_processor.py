"""
Batch Processing System for Phase 5: Advanced Batch Operations

This module provides comprehensive batch processing capabilities for handling
multiple audio files with queue management, progress tracking, and export automation.
"""

import os
import logging
import threading
import time
from typing import List, Dict, Any, Optional, Callable, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
import json
from queue import Queue, Empty

# Import with graceful fallback for missing dependencies
try:
    from .transcription import transcribe_file
    TRANSCRIPTION_AVAILABLE = True
except ImportError as e:
    logging.warning(f"Transcription not available: {e}")
    TRANSCRIPTION_AVAILABLE = False

try:
    from .translation import translate_text
    TRANSLATION_AVAILABLE = True
except ImportError as e:
    logging.warning(f"Translation not available: {e}")
    TRANSLATION_AVAILABLE = False

from .export_manager import ExportManager, ExportSession, TranscriptSegment

# Fallback functions for missing dependencies
def fallback_transcribe_file(*args, **kwargs):
    """Fallback transcription function."""
    raise RuntimeError("Transcription not available - missing dependencies")

def fallback_translate_text(*args, **kwargs):
    """Fallback translation function."""
    raise RuntimeError("Translation not available - missing dependencies")

if not TRANSCRIPTION_AVAILABLE:
    transcribe_file = fallback_transcribe_file

if not TRANSLATION_AVAILABLE:
    translate_text = fallback_translate_text


class JobStatus(Enum):
    """Status of a batch processing job."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskType(Enum):
    """Type of processing task."""
    TRANSCRIBE_ONLY = "transcribe_only"
    TRANSLATE_ONLY = "translate_only"
    TRANSCRIBE_AND_TRANSLATE = "transcribe_and_translate"


@dataclass
class BatchJob:
    """Represents a single batch processing job."""
    id: str
    file_path: str
    task_type: TaskType
    status: JobStatus = JobStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Processing parameters
    model_size: str = "base"
    target_language: Optional[str] = None
    beam_size: int = 5
    vad_filter: bool = True
    preferred_device: Optional[str] = None

    # Results
    transcription: str = ""
    translation: str = ""
    processing_time: float = 0.0
    error_message: str = ""

    # Progress tracking
    progress: float = 0.0  # 0.0 to 1.0
    current_stage: str = ""

    # Export settings
    export_formats: List[str] = field(default_factory=list)
    export_directory: str = ""

    def __post_init__(self):
        """Post-initialization processing."""
        if not self.id:
            # Generate unique ID based on filename and timestamp
            base_name = os.path.splitext(os.path.basename(self.file_path))[0]
            timestamp = self.created_at.strftime("%Y%m%d_%H%M%S")
            self.id = f"{base_name}_{timestamp}"


@dataclass
class BatchConfiguration:
    """Configuration for batch processing operations."""
    max_concurrent_jobs: int = 2
    auto_retry_failed: bool = True
    retry_attempts: int = 2
    save_intermediate_results: bool = True
    auto_export: bool = False

    # Default processing parameters
    default_model_size: str = "base"
    default_beam_size: int = 5
    default_vad_filter: bool = True
    default_device: Optional[str] = None

    # Export settings
    default_export_formats: List[str] = field(default_factory=lambda: ["txt", "json"])
    export_base_directory: str = ""


class BatchProcessor:
    """Manages batch processing of audio files."""

    def __init__(self, config: Optional[BatchConfiguration] = None):
        """
        Initialize batch processor.

        Args:
            config: Batch processing configuration
        """
        self.config = config or BatchConfiguration()
        self.jobs: Dict[str, BatchJob] = {}
        self.job_queue = Queue()
        self.active_jobs: Dict[str, threading.Thread] = {}

        # Progress callbacks
        self.progress_callbacks: List[Callable[[str, float, str], None]] = []
        self.job_complete_callbacks: List[Callable[[BatchJob], None]] = []

        # Statistics
        self.stats = {
            "total_jobs": 0,
            "completed_jobs": 0,
            "failed_jobs": 0,
            "total_processing_time": 0.0
        }

        # Control flags
        self.is_running = False
        self.should_stop = False

        # Export manager
        self.export_manager = ExportManager()

        # Start processing thread
        self.processing_thread = None

        logging.info(f"Batch processor initialized with max {self.config.max_concurrent_jobs} concurrent jobs")

    def add_job(self, file_path: str, task_type: TaskType, **kwargs) -> str:
        """
        Add a new job to the batch queue.

        Args:
            file_path: Path to audio file
            task_type: Type of processing task
            **kwargs: Additional job parameters

        Returns:
            Job ID
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Audio file not found: {file_path}")

        # Create job with default parameters
        job = BatchJob(
            id="",  # Will be auto-generated
            file_path=file_path,
            task_type=task_type,
            model_size=kwargs.get("model_size", self.config.default_model_size),
            target_language=kwargs.get("target_language"),
            beam_size=kwargs.get("beam_size", self.config.default_beam_size),
            vad_filter=kwargs.get("vad_filter", self.config.default_vad_filter),
            preferred_device=kwargs.get("preferred_device", self.config.default_device),
            export_formats=kwargs.get("export_formats", self.config.default_export_formats.copy()),
            export_directory=kwargs.get("export_directory", self.config.export_base_directory)
        )

        # Ensure unique job ID
        base_id = job.id
        counter = 1
        while job.id in self.jobs:
            job.id = f"{base_id}_{counter}"
            counter += 1

        self.jobs[job.id] = job
        self.job_queue.put(job.id)
        self.stats["total_jobs"] += 1

        logging.info(f"Added job {job.id}: {os.path.basename(file_path)} ({task_type.value})")
        return job.id

    def add_multiple_jobs(self, file_paths: List[str], task_type: TaskType, **kwargs) -> List[str]:
        """
        Add multiple jobs at once.

        Args:
            file_paths: List of audio file paths
            task_type: Type of processing task
            **kwargs: Additional job parameters

        Returns:
            List of job IDs
        """
        job_ids = []
        for file_path in file_paths:
            try:
                job_id = self.add_job(file_path, task_type, **kwargs)
                job_ids.append(job_id)
            except FileNotFoundError as e:
                logging.warning(str(e))

        logging.info(f"Added {len(job_ids)} jobs to batch queue")
        return job_ids

    def start_processing(self) -> None:
        """Start the batch processing thread."""
        if self.is_running:
            logging.warning("Batch processing already running")
            return

        self.is_running = True
        self.should_stop = False

        self.processing_thread = threading.Thread(target=self._processing_loop, daemon=True)
        self.processing_thread.start()

        logging.info("Batch processing started")

    def stop_processing(self, wait: bool = True) -> None:
        """
        Stop batch processing.

        Args:
            wait: Whether to wait for current jobs to complete
        """
        self.should_stop = True

        if wait and self.processing_thread:
            self.processing_thread.join(timeout=30)

        # Cancel any active jobs
        for job_id, thread in list(self.active_jobs.items()):
            if thread.is_alive():
                self.jobs[job_id].status = JobStatus.CANCELLED
                # Note: Can't forcefully terminate threads in Python,
                # jobs will need to check should_stop flag

        self.is_running = False
        logging.info("Batch processing stopped")

    def _processing_loop(self) -> None:
        """Main processing loop for handling batch jobs."""
        while not self.should_stop:
            try:
                # Clean up completed active jobs
                completed_jobs = []
                for job_id, thread in list(self.active_jobs.items()):
                    if not thread.is_alive():
                        completed_jobs.append(job_id)

                for job_id in completed_jobs:
                    del self.active_jobs[job_id]

                # Check if we can start new jobs
                if len(self.active_jobs) < self.config.max_concurrent_jobs:
                    try:
                        # Get next job from queue (with timeout to allow checking should_stop)
                        job_id = self.job_queue.get(timeout=1.0)

                        # Start processing job
                        job_thread = threading.Thread(
                            target=self._process_job,
                            args=(job_id,),
                            daemon=True
                        )
                        job_thread.start()
                        self.active_jobs[job_id] = job_thread

                    except Empty:
                        # No jobs in queue, continue
                        pass
                else:
                    # Max concurrent jobs reached, wait a bit
                    time.sleep(0.5)

            except Exception as e:
                logging.error(f"Error in batch processing loop: {e}")
                time.sleep(1.0)

        # Wait for active jobs to complete
        for job_id, thread in self.active_jobs.items():
            thread.join(timeout=10)
            if thread.is_alive():
                logging.warning(f"Job {job_id} did not complete cleanly")

    def _process_job(self, job_id: str) -> None:
        """
        Process a single job.

        Args:
            job_id: ID of job to process
        """
        job = self.jobs[job_id]

        try:
            job.status = JobStatus.IN_PROGRESS
            job.started_at = datetime.now()
            start_time = time.time()

            self._update_progress(job_id, 0.0, "Starting job")

            # Create progress callback for this job
            def progress_callback(progress: float, elapsed: float):
                if self.should_stop:
                    raise InterruptedError("Processing stopped by user")
                self._update_progress(job_id, progress * 0.5, job.current_stage)

            # Step 1: Transcription (if needed)
            if job.task_type in [TaskType.TRANSCRIBE_ONLY, TaskType.TRANSCRIBE_AND_TRANSLATE]:
                job.current_stage = "Transcribing audio"
                self._update_progress(job_id, 0.1, job.current_stage)

                job.transcription = transcribe_file(
                    job.file_path,
                    job.model_size,
                    min_vram_gb=6,  # Default VRAM requirement
                    progress_callback=progress_callback,
                    beam_size=job.beam_size,
                    vad_filter=job.vad_filter,
                    preferred_device=job.preferred_device
                )

                self._update_progress(job_id, 0.5, "Transcription completed")

            # Step 2: Translation (if needed)
            if job.task_type in [TaskType.TRANSLATE_ONLY, TaskType.TRANSCRIBE_AND_TRANSLATE]:
                if job.task_type == TaskType.TRANSLATE_ONLY:
                    # Need existing transcription for translation-only jobs
                    if not job.transcription:
                        raise ValueError("No transcription available for translation")

                if job.target_language:
                    job.current_stage = f"Translating to {job.target_language}"
                    self._update_progress(job_id, 0.6, job.current_stage)

                    # Translation progress callback
                    def translation_progress(progress: float, elapsed: float):
                        if self.should_stop:
                            raise InterruptedError("Processing stopped by user")
                        self._update_progress(job_id, 0.5 + progress * 0.3, job.current_stage)

                    job.translation = translate_text(
                        job.transcription,
                        job.target_language,
                        progress_callback=translation_progress
                    )

                    self._update_progress(job_id, 0.8, "Translation completed")

            # Step 3: Export (if requested)
            if job.export_formats and self.config.auto_export:
                job.current_stage = "Exporting results"
                self._update_progress(job_id, 0.85, job.current_stage)

                self._export_job_results(job)

                self._update_progress(job_id, 0.95, "Export completed")

            # Job completed successfully
            job.processing_time = time.time() - start_time
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.now()

            self.stats["completed_jobs"] += 1
            self.stats["total_processing_time"] += job.processing_time

            self._update_progress(job_id, 1.0, "Job completed successfully")

            # Notify completion callbacks
            for callback in self.job_complete_callbacks:
                try:
                    callback(job)
                except Exception as e:
                    logging.error(f"Error in job completion callback: {e}")

            logging.info(f"Job {job_id} completed successfully in {job.processing_time:.2f}s")

        except Exception as e:
            # Job failed
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now()
            job.processing_time = time.time() - start_time

            self.stats["failed_jobs"] += 1

            self._update_progress(job_id, 0.0, f"Job failed: {str(e)}")

            logging.error(f"Job {job_id} failed: {e}")

            # Retry logic
            if self.config.auto_retry_failed and not isinstance(e, InterruptedError):
                # Add retry logic here if needed
                pass

    def _export_job_results(self, job: BatchJob) -> None:
        """Export job results in requested formats."""
        if not job.export_directory:
            job.export_directory = os.path.dirname(job.file_path)

        # Ensure export directory exists
        os.makedirs(job.export_directory, exist_ok=True)

        # Create export session
        session = ExportSession(
            title=os.path.splitext(os.path.basename(job.file_path))[0],
            source_file=job.file_path,
            transcription=job.transcription,
            translation=job.translation if job.translation else None,
            source_language="en",  # Default, could be detected
            target_language=job.target_language,
            created_at=job.started_at,
            processing_time=job.processing_time,
            device_used=job.preferred_device or "auto",
            model_info={"transcription_model": job.model_size}
        )

        # Export in all requested formats
        export_results = self.export_manager.batch_export(
            session, job.export_directory, job.export_formats
        )

        # Log export results
        successful_exports = [fmt for fmt, success in export_results.items() if success]
        failed_exports = [fmt for fmt, success in export_results.items() if not success]

        if successful_exports:
            logging.info(f"Job {job.id} exported to: {', '.join(successful_exports)}")

        if failed_exports:
            logging.warning(f"Job {job.id} failed exports: {', '.join(failed_exports)}")

    def _update_progress(self, job_id: str, progress: float, stage: str) -> None:
        """Update job progress and notify callbacks."""
        if job_id in self.jobs:
            self.jobs[job_id].progress = progress
            self.jobs[job_id].current_stage = stage

            # Notify progress callbacks
            for callback in self.progress_callbacks:
                try:
                    callback(job_id, progress, stage)
                except Exception as e:
                    logging.error(f"Error in progress callback: {e}")

    def get_job(self, job_id: str) -> Optional[BatchJob]:
        """Get job by ID."""
        return self.jobs.get(job_id)

    def get_all_jobs(self) -> List[BatchJob]:
        """Get all jobs."""
        return list(self.jobs.values())

    def get_jobs_by_status(self, status: JobStatus) -> List[BatchJob]:
        """Get jobs by status."""
        return [job for job in self.jobs.values() if job.status == status]

    def cancel_job(self, job_id: str) -> bool:
        """
        Cancel a job.

        Args:
            job_id: ID of job to cancel

        Returns:
            True if job was cancelled, False if not found or already completed
        """
        job = self.jobs.get(job_id)
        if not job:
            return False

        if job.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
            return False

        if job.status == JobStatus.PENDING:
            # Remove from queue if possible
            job.status = JobStatus.CANCELLED
            job.completed_at = datetime.now()
            return True

        if job.status == JobStatus.IN_PROGRESS:
            # Mark for cancellation (thread will check should_stop flag)
            job.status = JobStatus.CANCELLED
            job.completed_at = datetime.now()
            return True

        return False

    def clear_completed_jobs(self) -> int:
        """
        Clear completed and failed jobs from memory.

        Returns:
            Number of jobs cleared
        """
        jobs_to_remove = []

        for job_id, job in self.jobs.items():
            if job.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
                jobs_to_remove.append(job_id)

        for job_id in jobs_to_remove:
            del self.jobs[job_id]

        logging.info(f"Cleared {len(jobs_to_remove)} completed jobs")
        return len(jobs_to_remove)

    def get_statistics(self) -> Dict[str, Any]:
        """Get batch processing statistics."""
        current_stats = self.stats.copy()

        # Add real-time statistics
        current_stats.update({
            "pending_jobs": len(self.get_jobs_by_status(JobStatus.PENDING)),
            "in_progress_jobs": len(self.get_jobs_by_status(JobStatus.IN_PROGRESS)),
            "completed_jobs": len(self.get_jobs_by_status(JobStatus.COMPLETED)),
            "failed_jobs": len(self.get_jobs_by_status(JobStatus.FAILED)),
            "cancelled_jobs": len(self.get_jobs_by_status(JobStatus.CANCELLED)),
            "total_jobs_in_memory": len(self.jobs),
            "active_threads": len(self.active_jobs),
            "is_running": self.is_running,
            "queue_size": self.job_queue.qsize()
        })

        # Calculate success rate
        total_finished = current_stats["completed_jobs"] + current_stats["failed_jobs"]
        if total_finished > 0:
            current_stats["success_rate"] = current_stats["completed_jobs"] / total_finished
        else:
            current_stats["success_rate"] = 0.0

        # Calculate average processing time
        if current_stats["completed_jobs"] > 0:
            current_stats["avg_processing_time"] = (
                current_stats["total_processing_time"] / current_stats["completed_jobs"]
            )
        else:
            current_stats["avg_processing_time"] = 0.0

        return current_stats

    def save_job_results(self, output_file: str) -> bool:
        """
        Save job results to JSON file.

        Args:
            output_file: Path to output JSON file

        Returns:
            True if successful, False otherwise
        """
        try:
            # Prepare data for JSON serialization
            jobs_data = []
            for job in self.jobs.values():
                job_data = {
                    "id": job.id,
                    "file_path": job.file_path,
                    "task_type": job.task_type.value,
                    "status": job.status.value,
                    "created_at": job.created_at.isoformat(),
                    "started_at": job.started_at.isoformat() if job.started_at else None,
                    "completed_at": job.completed_at.isoformat() if job.completed_at else None,
                    "model_size": job.model_size,
                    "target_language": job.target_language,
                    "transcription": job.transcription,
                    "translation": job.translation,
                    "processing_time": job.processing_time,
                    "error_message": job.error_message,
                    "progress": job.progress,
                    "export_formats": job.export_formats
                }
                jobs_data.append(job_data)

            # Save to file
            output_data = {
                "batch_results": jobs_data,
                "statistics": self.get_statistics(),
                "export_timestamp": datetime.now().isoformat()
            }

            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)

            logging.info(f"Batch results saved to {output_file}")
            return True

        except Exception as e:
            logging.error(f"Failed to save batch results: {e}")
            return False

    def add_progress_callback(self, callback: Callable[[str, float, str], None]) -> None:
        """Add a progress callback function."""
        self.progress_callbacks.append(callback)

    def add_job_complete_callback(self, callback: Callable[[BatchJob], None]) -> None:
        """Add a job completion callback function."""
        self.job_complete_callbacks.append(callback)

    def remove_progress_callback(self, callback: Callable[[str, float, str], None]) -> None:
        """Remove a progress callback function."""
        if callback in self.progress_callbacks:
            self.progress_callbacks.remove(callback)

    def remove_job_complete_callback(self, callback: Callable[[BatchJob], None]) -> None:
        """Remove a job completion callback function."""
        if callback in self.job_complete_callbacks:
            self.job_complete_callbacks.remove(callback)


# Global batch processor instance
_batch_processor = None


def get_batch_processor() -> BatchProcessor:
    """Get global batch processor instance."""
    global _batch_processor
    if _batch_processor is None:
        _batch_processor = BatchProcessor()
    return _batch_processor