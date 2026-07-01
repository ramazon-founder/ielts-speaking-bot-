"""Audio processing pipeline.

Handles the complete audio lifecycle from download to preprocessed WAV:
1. Download audio from Telegram
2. Validate format, duration, file size
3. Convert to mono WAV with normalized sample rate
4. Extract metadata and compute checksum
5. Store audio file reference in database
6. Clean up temporary files after processing
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import shutil
import struct
import tempfile
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import UUID

logger = logging.getLogger(__name__)


# ─── Audio Metadata ──────────────────────────────────────────────────────────


@dataclass
class AudioMetadata:
    """Metadata extracted from a processed audio file."""

    file_path: str
    original_filename: str
    original_format: str  # ogg, mp3, wav, etc.
    converted_format: str = "wav"
    sample_rate: int = 16000
    channels: int = 1
    duration_seconds: float = 0.0
    file_size_bytes: int = 0
    checksum_sha256: str = ""
    bit_depth: int = 16
    encoding: str = "pcm_s16le"

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_path": self.file_path,
            "original_format": self.original_format,
            "converted_format": self.converted_format,
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "duration_seconds": round(self.duration_seconds, 2),
            "file_size_bytes": self.file_size_bytes,
            "checksum_sha256": self.checksum_sha256,
            "bit_depth": self.bit_depth,
        }


# ─── Validation Result ──────────────────────────────────────────────────────


@dataclass
class ValidationResult:
    """Result of audio validation."""

    is_valid: bool
    format_ok: bool = True
    duration_ok: bool = True
    file_size_ok: bool = True
    quality_ok: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


# ─── Audio Processor ─────────────────────────────────────────────────────────


class AudioProcessor:
    """Processes audio files for the evaluation pipeline.

    Handles download, validation, format conversion, metadata extraction,
    and cleanup. Designed for production use with proper error handling
    and resource management.
    """

    SUPPORTED_FORMATS = frozenset({"ogg", "opus", "mp3", "wav", "m4a", "flac", "webm"})
    REQUIRED_SAMPLE_RATE = 16000
    MAX_FILE_SIZE_MB = 25
    MIN_DURATION_SECONDS = 2.0
    MAX_DURATION_SECONDS = 300.0

    def __init__(
        self,
        storage_path: str = "./data/audio",
        ffmpeg_path: str = "ffmpeg",
    ) -> None:
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)
        self._ffmpeg = ffmpeg_path
        self._temp_dir: Path | None = None

    async def process_audio(
        self,
        audio_bytes: bytes,
        original_filename: str,
        submission_id: str,
        *,
        expected_format: str | None = None,
    ) -> tuple[AudioMetadata, Path]:
        """Full audio processing pipeline.

        Args:
            audio_bytes: Raw audio file bytes.
            original_filename: Original filename from Telegram (e.g., "voice_123.ogg").
            submission_id: The submission UUID for storage naming.
            expected_format: Optional expected format hint.

        Returns:
            Tuple of (metadata, processed_file_path).

        Raises:
            AudioValidationError: If validation fails.
            AudioProcessingError: If conversion fails.
        """
        # Determine format
        original_format = self._detect_format(original_filename, expected_format)

        # Create temp directory for this processing session
        self._temp_dir = Path(tempfile.mkdtemp(prefix=f"audio_{submission_id}_"))
        try:
            # Step 1: Write raw audio to temp file
            raw_path = self._temp_dir / f"input.{original_format}"
            raw_path.write_bytes(audio_bytes)

            # Step 2: Validate
            validation = await self._validate(raw_path, original_format, len(audio_bytes))
            if not validation.is_valid:
                raise AudioValidationError(validation.errors)

            # Step 3: Convert to mono 16kHz WAV
            wav_path = self._temp_dir / "processed.wav"
            await self._convert_to_wav(raw_path, wav_path, original_format)

            # Step 4: Extract metadata from converted WAV
            metadata = self._extract_wav_metadata(wav_path, original_filename, original_format)

            # Step 5: Compute checksum
            metadata.checksum_sha256 = self._compute_checksum(wav_path)
            metadata.file_size_bytes = wav_path.stat().st_size

            # Step 6: Move to permanent storage
            storage_path = self._storage_path / submission_id
            storage_path.mkdir(parents=True, exist_ok=True)
            dest = storage_path / f"processed.wav"
            shutil.copy2(str(wav_path), str(dest))
            metadata.file_path = str(dest)

            logger.info(
                "Audio processed: %s (%.1fs, %d bytes, %dHz)",
                original_filename,
                metadata.duration_seconds,
                metadata.file_size_bytes,
                metadata.sample_rate,
            )

            return metadata, dest

        finally:
            # Cleanup temp directory
            await self._cleanup_temp()

    async def _validate(
        self,
        audio_path: Path,
        original_format: str,
        file_size: int,
    ) -> ValidationResult:
        """Validate audio file properties."""
        result = ValidationResult(is_valid=True)

        # Format check
        if original_format not in self.SUPPORTED_FORMATS:
            result.format_ok = False
            result.errors.append(
                f"Unsupported format: {original_format}. "
                f"Supported: {', '.join(sorted(self.SUPPORTED_FORMATS))}"
            )

        # File size check
        max_bytes = self.MAX_FILE_SIZE_MB * 1024 * 1024
        if file_size > max_bytes:
            result.file_size_ok = False
            result.errors.append(
                f"File too large: {file_size / 1024 / 1024:.1f}MB "
                f"(max {self.MAX_FILE_SIZE_MB}MB)"
            )
        if file_size == 0:
            result.file_size_ok = False
            result.errors.append("File is empty")

        # Duration check (try to read it)
        try:
            duration = await self._probe_duration(audio_path, original_format)
            if duration < self.MIN_DURATION_SECONDS:
                result.duration_ok = False
                result.errors.append(
                    f"Audio too short: {duration:.1f}s "
                    f"(min {self.MIN_DURATION_SECONDS}s)"
                )
            elif duration > self.MAX_DURATION_SECONDS:
                result.duration_ok = False
                result.errors.append(
                    f"Audio too long: {duration:.1f}s "
                    f"(max {self.MAX_DURATION_SECONDS}s)"
                )
        except Exception as e:
            result.warnings.append(f"Could not probe duration: {e}")

        result.is_valid = (
            result.format_ok and result.duration_ok and result.file_size_ok
        )
        return result

    async def _probe_duration(self, audio_path: Path, format_hint: str) -> float:
        """Probe audio duration using ffprobe."""
        try:
            cmd = [
                "ffprobe",
                "-v", "quiet",
                "-show_entries", "format=duration",
                "-of", "csv=p=0",
                str(audio_path),
            ]
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await proc.communicate()
            if proc.returncode == 0 and stdout:
                return float(stdout.decode().strip())
        except FileNotFoundError:
            logger.warning("ffprobe not found, skipping duration check")
        except Exception as e:
            logger.warning("Duration probe failed: %s", e)

        # Fallback: estimate from file size for common formats
        return 0.0

    async def _convert_to_wav(
        self,
        input_path: Path,
        output_path: Path,
        input_format: str,
    ) -> None:
        """Convert audio to mono 16kHz WAV using ffmpeg."""
        cmd = [
            self._ffmpeg,
            "-y",  # Overwrite output
            "-i", str(input_path),
            "-ac", "1",  # Mono
            "-ar", str(self.REQUIRED_SAMPLE_RATE),  # 16kHz
            "-sample_fmt", "s16",  # 16-bit
            "-f", "wav",
            str(output_path),
        ]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await proc.communicate()
            if proc.returncode != 0:
                raise AudioProcessingError(
                    f"ffmpeg conversion failed (exit {proc.returncode}): "
                    f"{stderr.decode()[:500]}"
                )
        except FileNotFoundError:
            # ffmpeg not available — try to use raw file if already WAV
            if input_format == "wav":
                shutil.copy2(str(input_path), str(output_path))
                logger.warning("ffmpeg not found, using raw WAV (no conversion)")
            else:
                raise AudioProcessingError(
                    "ffmpeg is required for audio conversion but was not found. "
                    "Install ffmpeg or provide WAV audio."
                )

    def _extract_wav_metadata(
        self,
        wav_path: Path,
        original_filename: str,
        original_format: str,
    ) -> AudioMetadata:
        """Extract metadata from a WAV file."""
        try:
            with wave.open(str(wav_path), "rb") as wf:
                sample_rate = wf.getframerate()
                channels = wf.getnchannels()
                frames = wf.getnframes()
                sample_width = wf.getsampwidth()
                duration = frames / sample_rate if sample_rate > 0 else 0.0
                bit_depth = sample_width * 8

                return AudioMetadata(
                    file_path=str(wav_path),
                    original_filename=original_filename,
                    original_format=original_format,
                    sample_rate=sample_rate,
                    channels=channels,
                    duration_seconds=duration,
                    bit_depth=bit_depth,
                )
        except Exception:
            # Fallback if wave module can't read the file
            return AudioMetadata(
                file_path=str(wav_path),
                original_filename=original_filename,
                original_format=original_format,
                file_size_bytes=wav_path.stat().st_size,
            )

    def _compute_checksum(self, file_path: Path) -> str:
        """Compute SHA-256 checksum of a file."""
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    def _detect_format(
        self, filename: str, expected_format: str | None = None
    ) -> str:
        """Detect audio format from filename or Telegram conventions."""
        if expected_format:
            return expected_format.lower()

        # Telegram voice messages are typically .ogg (opus codec)
        if "." in filename:
            ext = filename.rsplit(".", 1)[-1].lower()
            if ext in self.SUPPORTED_FORMATS:
                return ext

        # Default: ogg (Telegram voice default)
        return "ogg"

    async def _cleanup_temp(self) -> None:
        """Remove temporary processing directory."""
        if self._temp_dir and self._temp_dir.exists():
            try:
                shutil.rmtree(str(self._temp_dir))
                self._temp_dir = None
            except Exception:
                logger.warning(
                    "Failed to cleanup temp dir: %s", self._temp_dir, exc_info=True
                )

    async def cleanup_submission_audio(self, submission_id: str) -> bool:
        """Clean up stored audio files after processing is complete.

        Returns True if cleanup succeeded.
        """
        storage_path = self._storage_path / submission_id
        if storage_path.exists():
            try:
                shutil.rmtree(str(storage_path))
                return True
            except Exception:
                logger.warning(
                    "Failed to cleanup audio: %s", submission_id, exc_info=True
                )
                return False
        return True


# ─── Exceptions ──────────────────────────────────────────────────────────────


class AudioValidationError(Exception):
    """Raised when audio validation fails."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__(f"Audio validation failed: {'; '.join(errors)}")


class AudioProcessingError(Exception):
    """Raised when audio processing/conversion fails."""
